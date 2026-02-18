"""Approval queue page for Gradio dashboard."""

import gradio as gr
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc

from src.config.database import get_db_context
from src.models.approval import Approval, ApprovalStatus


def get_pending_approvals() -> List[Dict[str, Any]]:
    """Get pending approval requests.

    Returns:
        List of approval dictionaries
    """
    with get_db_context() as db:
        approvals = db.query(Approval).filter(
            Approval.status == ApprovalStatus.PENDING,
        ).order_by(desc(Approval.created_at)).all()

        result = []
        for approval in approvals:
            result.append({
                "id": approval.id,
                "request_id": approval.request_id,
                "user_id": approval.user_id,
                "tool_name": approval.tool_name,
                "reason": approval.reason or "",
                "created_at": approval.created_at.isoformat() if approval.created_at else "",
            })

        return result


def format_approvals_table(approvals: List[Dict[str, Any]]) -> str:
    """Format approvals as a table.

    Args:
        approvals: List of approval dictionaries

    Returns:
        Formatted table string
    """
    if not approvals:
        return "No pending approvals."

    headers = ["Request ID", "User ID", "Tool", "Reason", "Created At"]
    rows = []

    for approval in approvals:
        rows.append([
            approval.get("request_id", "")[:8],  # Shortened ID
            str(approval.get("user_id", "")),
            approval.get("tool_name", ""),
            approval.get("reason", "")[:50],  # Truncated
            approval.get("created_at", "")[:19] if approval.get("created_at") else "",
        ])

    table = "| " + " | ".join(headers) + " |\n"
    table += "| " + " | ".join(["---"] * len(headers)) + " |\n"

    for row in rows:
        table += "| " + " | ".join(row) + " |\n"

    return table


def create_approval_queue_page() -> gr.Blocks:
    """Create approval queue page.

    Returns:
        Gradio Blocks interface
    """
    with gr.Blocks() as page:
        gr.Markdown("# Approval Queue")

        gr.Markdown("## Pending Approvals")
        refresh_btn = gr.Button("Refresh", variant="primary")
        approvals_display = gr.Markdown()

        refresh_btn.click(
            fn=lambda: format_approvals_table(get_pending_approvals()),
            outputs=[approvals_display],
        )

        page.load(
            fn=lambda: format_approvals_table(get_pending_approvals()),
            outputs=[approvals_display],
        )

    return page

