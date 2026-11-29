"""Email trigger executor — passes injected email data to downstream nodes."""

from app.engine.base import BaseNodeExecutor, ExecutionContext, NodeResult
from app.engine.registry import register_executor


class EmailTriggerExecutor(BaseNodeExecutor):
    def execute(
        self,
        node_id: str,
        config: dict,
        inputs: dict,
        context: ExecutionContext,
    ) -> NodeResult:
        trigger_data = inputs.get("_trigger_data")
        if not trigger_data:
            return NodeResult(
                node_id=node_id,
                status="failed",
                error="No trigger data. Email triggers run automatically via polling.",
            )

        return NodeResult(
            node_id=node_id,
            status="completed",
            output={
                "message_id": trigger_data.get("message_id", ""),
                "thread_id": trigger_data.get("thread_id", ""),
                "subject": trigger_data.get("subject", ""),
                "from": trigger_data.get("from", ""),
                "to": trigger_data.get("to", ""),
                "snippet": trigger_data.get("snippet", ""),
                "label_ids": trigger_data.get("label_ids", []),
                "date": trigger_data.get("date", ""),
            },
        )


register_executor("email_trigger", EmailTriggerExecutor())
