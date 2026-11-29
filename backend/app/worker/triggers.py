"""Periodic trigger polling tasks."""

import logging
from datetime import UTC, datetime

from sqlmodel import Session, select

from app.core.config import settings
from app.core.db import get_engine
from app.engine.base import ExecutionContext
from app.engine.executors._google_helpers import get_google_credentials, google_api_request
from app.models.connection import Connection
from app.models.execution import WorkflowExecution
from app.models.workflow import Workflow
from app.worker.celery_app import app

logger = logging.getLogger(__name__)

GMAIL_API = "https://gmail.googleapis.com/gmail/v1/users/me"


def _extract_email_trigger_node(workflow: Workflow) -> dict | None:
    """Find the email_trigger node in a workflow definition."""
    for node in workflow.definition.get("nodes", []):
        if node.get("type") == "email_trigger":
            return node
    return None


def _resolve_label_id(
    label_name: str,
    access_token: str,
    conn: Connection,
    ctx: ExecutionContext,
) -> str | None:
    result = google_api_request(
        "GET",
        f"{GMAIL_API}/labels",
        access_token,
        None,
        conn,
        ctx,
    )
    for label in result.get("labels", []):
        if label.get("name", "").lower() == label_name.lower():
            return label["id"]
    return None


def _fetch_message_detail(
    message_id: str,
    access_token: str,
    conn: Connection,
    ctx: ExecutionContext,
) -> dict:
    url = (
        f"{GMAIL_API}/messages/{message_id}"
        "?format=metadata"
        "&metadataHeaders=Subject"
        "&metadataHeaders=From"
        "&metadataHeaders=To"
        "&metadataHeaders=Date"
    )
    data = google_api_request("GET", url, access_token, None, conn, ctx)

    headers = {h["name"].lower(): h["value"] for h in data.get("payload", {}).get("headers", [])}
    return {
        "message_id": data.get("id", ""),
        "thread_id": data.get("threadId", ""),
        "subject": headers.get("subject", ""),
        "from": headers.get("from", ""),
        "to": headers.get("to", ""),
        "snippet": data.get("snippet", ""),
        "label_ids": data.get("labelIds", []),
        "date": headers.get("date", ""),
        "history_id": data.get("historyId", ""),
    }


def _poll_single_workflow(workflow: Workflow, session: Session) -> None:
    """Poll Gmail for a single workflow's email trigger."""
    node = _extract_email_trigger_node(workflow)
    if not node:
        return

    config = node.get("config", {})
    connection_id = config.get("connection_id")
    label_name = config.get("label", "").strip()

    if not connection_id or not label_name:
        return

    ctx = ExecutionContext(
        workspace_id=workflow.workspace_id,
        user_id=workflow.created_by,
        session=session,
        encryption_key=settings.encryption_key,
    )

    try:
        access_token, conn = get_google_credentials(connection_id, ctx)
    except Exception:
        logger.warning("Failed to get credentials for workflow %s", workflow.id, exc_info=True)
        return

    label_id = _resolve_label_id(label_name, access_token, conn, ctx)
    if not label_id:
        logger.warning("Label '%s' not found for workflow %s", label_name, workflow.id)
        return

    cursor = dict(workflow.trigger_cursor) if workflow.trigger_cursor else {}
    last_history_id = cursor.get("last_history_id")

    if not last_history_id:
        # First poll — establish cursor without firing workflows
        url = f"{GMAIL_API}/messages?labelIds={label_id}&maxResults=5"
        try:
            result = google_api_request("GET", url, access_token, None, conn, ctx)
        except Exception:
            logger.warning("Gmail list failed for workflow %s", workflow.id, exc_info=True)
            return

        messages = result.get("messages", [])
        if messages:
            detail = _fetch_message_detail(messages[0]["id"], access_token, conn, ctx)
            cursor["last_history_id"] = detail.get("history_id")
        else:
            cursor["last_history_id"] = "0"

        cursor["last_polled_at"] = datetime.now(UTC).isoformat()
        workflow.trigger_cursor = cursor
        session.add(workflow)
        session.commit()
        logger.info("Initialized trigger cursor for workflow %s", workflow.id)
        return

    # Subsequent poll — use history API for new messages
    history_url = (
        f"{GMAIL_API}/history"
        f"?startHistoryId={last_history_id}"
        f"&labelId={label_id}"
        f"&historyTypes=messageAdded"
    )
    try:
        history_result = google_api_request("GET", history_url, access_token, None, conn, ctx)
    except RuntimeError as exc:
        if "404" in str(exc):
            # historyId too old — reset cursor
            logger.warning("History ID expired for workflow %s, resetting cursor", workflow.id)
            cursor.pop("last_history_id", None)
            workflow.trigger_cursor = cursor
            session.add(workflow)
            session.commit()
            return
        logger.warning("Gmail history failed for workflow %s", workflow.id, exc_info=True)
        return

    new_message_ids: list[str] = []
    for record in history_result.get("history", []):
        for added in record.get("messagesAdded", []):
            msg = added.get("message", {})
            if label_id in msg.get("labelIds", []):
                new_message_ids.append(msg["id"])

    # Deduplicate
    new_message_ids = list(dict.fromkeys(new_message_ids))

    latest_history_id = history_result.get("historyId", last_history_id)

    from app.worker.tasks import execute_workflow_task

    for msg_id in new_message_ids:
        try:
            detail = _fetch_message_detail(msg_id, access_token, conn, ctx)
        except Exception:
            logger.warning(
                "Failed to fetch message %s for workflow %s",
                msg_id,
                workflow.id,
                exc_info=True,
            )
            continue

        execution = WorkflowExecution(
            workflow_id=workflow.id,
            workspace_id=workflow.workspace_id,
            triggered_by=workflow.created_by,
            status="queued",
        )
        session.add(execution)
        session.flush()

        execute_workflow_task.delay(
            str(workflow.id),
            str(workflow.workspace_id),
            str(workflow.created_by),
            str(execution.id),
            trigger_inputs=detail,
        )

    cursor["last_history_id"] = latest_history_id
    cursor["last_polled_at"] = datetime.now(UTC).isoformat()
    workflow.trigger_cursor = cursor
    session.add(workflow)
    session.commit()

    if new_message_ids:
        logger.info("Triggered %d runs for workflow %s", len(new_message_ids), workflow.id)


@app.task(name="app.worker.triggers.poll_email_triggers")
def poll_email_triggers() -> dict:
    """Poll Gmail for all active workflows with email triggers."""
    with Session(get_engine()) as session:
        stmt = (
            select(Workflow)
            .where(Workflow.is_active == True)  # noqa: E712
            .where(Workflow.is_archived == False)  # noqa: E712
        )
        workflows = list(session.exec(stmt).all())

        triggered_count = 0
        for workflow in workflows:
            if not _extract_email_trigger_node(workflow):
                continue
            try:
                _poll_single_workflow(workflow, session)
                triggered_count += 1
            except Exception:
                logger.exception("Error polling workflow %s", workflow.id)

    return {"polled": triggered_count}
