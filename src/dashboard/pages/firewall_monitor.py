"""Firewall monitoring page for Gradio dashboard."""

import gradio as gr
from datetime import datetime, timedelta
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc

from src.config.database import get_db_context
from src.models.audit import AuditLog, AuditAction


def get_firewall_blocks(limit: int = 50) -> List[Dict[str, Any]]:
    """Get recent firewall blocks.

    Args:
        limit: Maximum number of blocks to return

    Returns:
        List of firewall block dictionaries
    """
    with get_db_context() as db:
        blocks = db.query(AuditLog).filter(
            AuditLog.action == AuditAction.FIREWALL_BLOCK,
        ).order_by(desc(AuditLog.timestamp)).limit(limit).all()

        result = []
        for block in blocks:
            result.append({
                "id": block.id,
                "timestamp": block.timestamp.isoformat() if block.timestamp else "",
                "user_id": block.user_id,
                "tool_name": block.tool_name or "",
                "reason": block.extra_metadata.get("reason", "") if block.extra_metadata else "",
            })

        return result


def format_firewall_blocks(blocks: List[Dict[str, Any]]) -> str:
    """Format firewall blocks as a table.

    Args:
        blocks: List of block dictionaries

    Returns:
        Formatted table string
    """
    if not blocks:
        return "No firewall blocks recorded."

    headers = ["ID", "Timestamp", "User ID", "Tool", "Reason"]
    rows = []

    for block in blocks:
        rows.append([
            str(block.get("id", "")),
            block.get("timestamp", "")[:19] if block.get("timestamp") else "",
            str(block.get("user_id", "")),
            block.get("tool_name", ""),
            block.get("reason", ""),
        ])

    table = "| " + " | ".join(headers) + " |\n"
    table += "| " + " | ".join(["---"] * len(headers)) + " |\n"

    for row in rows:
        table += "| " + " | ".join(row) + " |\n"

    return table


def create_firewall_monitor_page() -> gr.Blocks:
    """Create firewall monitoring page.

    Returns:
        Gradio Blocks interface
    """
    with gr.Blocks() as page:
        gr.Markdown("# Firewall Monitoring")

        gr.Markdown("## Recent Blocks")
        refresh_btn = gr.Button("Refresh", variant="primary")
        blocks_display = gr.Markdown()

        refresh_btn.click(
            fn=lambda: format_firewall_blocks(get_firewall_blocks()),
            outputs=[blocks_display],
        )

        page.load(
            fn=lambda: format_firewall_blocks(get_firewall_blocks()),
            outputs=[blocks_display],
        )

    return page

