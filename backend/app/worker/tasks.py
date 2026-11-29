"""Celery tasks for background workflow execution."""

import logging
import uuid
from datetime import UTC, datetime

from sqlmodel import Session

from app.core.config import settings
from app.core.db import get_engine
from app.engine import run_workflow
from app.engine.base import ExecutionContext
from app.models.execution import WorkflowExecution
from app.models.workflow import Workflow
from app.schemas.workflow import WorkflowDefinition
from app.worker.celery_app import app

logger = logging.getLogger(__name__)


@app.task(bind=True, name="app.worker.tasks.execute_workflow")
def execute_workflow_task(
    self,
    workflow_id: str,
    workspace_id: str,
    user_id: str,
    execution_id: str,
    trigger_inputs: dict | None = None,
) -> dict:
    wf_id = uuid.UUID(workflow_id)
    ws_id = uuid.UUID(workspace_id)
    u_id = uuid.UUID(user_id)
    ex_id = uuid.UUID(execution_id)

    with Session(get_engine()) as session:
        workflow = session.get(Workflow, wf_id)
        if workflow is None or workflow.workspace_id != ws_id:
            execution = session.get(WorkflowExecution, ex_id)
            if execution:
                execution.status = "failed"
                execution.error = "Workflow not found."
                execution.finished_at = datetime.now(UTC)
                session.commit()
            logger.error("Workflow %s not found in workspace %s", wf_id, ws_id)
            return {"status": "failed", "error": "Workflow not found."}

        definition = WorkflowDefinition.model_validate(workflow.definition)
        ctx = ExecutionContext(
            workspace_id=ws_id,
            user_id=u_id,
            session=session,
            encryption_key=settings.encryption_key,
        )

        try:
            result = run_workflow(
                definition,
                ctx,
                workflow_id=wf_id,
                execution_id=ex_id,
                trigger_inputs=trigger_inputs,
            )
            return {"status": result.status, "execution_id": str(result.execution_id)}
        except Exception:
            execution = session.get(WorkflowExecution, ex_id)
            if execution and execution.status in ("queued", "running"):
                execution.status = "failed"
                execution.error = "Unexpected worker error."
                execution.finished_at = datetime.now(UTC)
                session.commit()
            logger.exception("Workflow execution %s failed unexpectedly", ex_id)
            return {"status": "failed", "execution_id": str(ex_id)}
