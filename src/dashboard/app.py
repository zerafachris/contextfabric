"""Main Gradio dashboard application."""

import gradio as gr
from datetime import datetime, timedelta
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc

from src.config.database import get_db_context
from src.models.audit import AuditLog, AuditAction
from src.models.repository import Repository
from src.models.user import User
from src.config.settings import settings


def get_audit_logs(limit: int = 100, action_filter: str = "all") -> List[Dict[str, Any]]:
    """Get audit logs from database.

    Args:
        limit: Maximum number of logs to return
        action_filter: Filter by action type

    Returns:
        List of audit log dictionaries
    """
    with get_db_context() as db:
        query = db.query(AuditLog).order_by(desc(AuditLog.timestamp))

        if action_filter != "all":
            query = query.filter(AuditLog.action == AuditAction(action_filter))

        logs = query.limit(limit).all()

        result = []
        for log in logs:
            result.append({
                "id": log.id,
                "timestamp": log.timestamp.isoformat() if log.timestamp else "",
                "user_id": log.user_id,
                "action": log.action.value if log.action else "",
                "tool_name": log.tool_name or "",
                "repository_id": log.repository_id or "",
            })

        return result


def get_repositories() -> List[Dict[str, Any]]:
    """Get list of connected repositories.

    Returns:
        List of repository dictionaries
    """
    with get_db_context() as db:
        repos = db.query(Repository).all()

        result = []
        for repo in repos:
            result.append({
                "id": repo.id,
                "vcs_type": repo.vcs_type.value if repo.vcs_type else "",
                "repo_path": repo.repo_path,
                "connected_at": repo.connected_at.isoformat() if repo.connected_at else "",
                "agents_md_paths": ", ".join(repo.agents_md_paths or []),
            })

        return result


def format_audit_logs_table(logs: List[Dict[str, Any]]) -> str:
    """Format audit logs as a table string.

    Args:
        logs: List of audit log dictionaries

    Returns:
        Formatted table string
    """
    if not logs:
        return "No audit logs found."

    headers = ["ID", "Timestamp", "User ID", "Action", "Tool Name", "Repository ID"]
    rows = []

    for log in logs:
        rows.append([
            str(log.get("id", "")),
            log.get("timestamp", "")[:19] if log.get("timestamp") else "",
            str(log.get("user_id", "")),
            log.get("action", ""),
            log.get("tool_name", ""),
            str(log.get("repository_id", "")) if log.get("repository_id") else "",
        ])

    # Create markdown table
    table = "| " + " | ".join(headers) + " |\n"
    table += "| " + " | ".join(["---"] * len(headers)) + " |\n"

    for row in rows:
        table += "| " + " | ".join(row) + " |\n"

    return table


def format_repositories_table(repos: List[Dict[str, Any]]) -> str:
    """Format repositories as a table string.

    Args:
        repos: List of repository dictionaries

    Returns:
        Formatted table string
    """
    if not repos:
        return "No repositories connected."

    headers = ["ID", "VCS Type", "Repository Path", "Connected At", "AGENTS.md Paths"]
    rows = []

    for repo in repos:
        rows.append([
            str(repo.get("id", "")),
            repo.get("vcs_type", ""),
            repo.get("repo_path", ""),
            repo.get("connected_at", "")[:19] if repo.get("connected_at") else "",
            repo.get("agents_md_paths", ""),
        ])

    # Create markdown table
    table = "| " + " | ".join(headers) + " |\n"
    table += "| " + " | ".join(["---"] * len(headers)) + " |\n"

    for row in rows:
        table += "| " + " | ".join(row) + " |\n"

    return table


def refresh_audit_logs(action_filter: str) -> str:
    """Refresh audit logs display.

    Args:
        action_filter: Action filter

    Returns:
        Formatted audit logs table
    """
    logs = get_audit_logs(limit=100, action_filter=action_filter)
    return format_audit_logs_table(logs)


def refresh_repositories() -> str:
    """Refresh repositories display.

    Returns:
        Formatted repositories table
    """
    repos = get_repositories()
    return format_repositories_table(repos)


def create_dashboard() -> gr.Blocks:
    """Create and return Gradio dashboard.

    Returns:
        Gradio Blocks interface
    """
    with gr.Blocks(title="ContextFabric Dashboard") as dashboard:
        gr.Markdown("# ContextFabric - Mission Control Dashboard")

        with gr.Tabs():
            with gr.Tab("Audit Logs"):
                gr.Markdown("## Audit Logs")
                action_filter = gr.Dropdown(
                    choices=["all", "tool_call", "context_request", "firewall_block"],
                    value="all",
                    label="Filter by Action",
                )
                refresh_btn = gr.Button("Refresh", variant="primary")
                audit_logs_display = gr.Markdown()

                refresh_btn.click(
                    fn=refresh_audit_logs,
                    inputs=[action_filter],
                    outputs=[audit_logs_display],
                )

                # Initial load
                dashboard.load(
                    fn=refresh_audit_logs,
                    inputs=[action_filter],
                    outputs=[audit_logs_display],
                )

            with gr.Tab("Repositories"):
                gr.Markdown("## Connected Repositories")
                refresh_repos_btn = gr.Button("Refresh", variant="primary")
                repos_display = gr.Markdown()

                refresh_repos_btn.click(
                    fn=refresh_repositories,
                    outputs=[repos_display],
                )

                # Initial load
                dashboard.load(
                    fn=refresh_repositories,
                    outputs=[repos_display],
                )

            with gr.Tab("Users"):
                gr.Markdown("## User Management")
                gr.Markdown("User management features will be available in Phase 3.")

            with gr.Tab("Policy Manager"):
                with gr.Blocks() as policy_tab:
                    from src.dashboard.pages.policy_manager import (
                        get_policies,
                        format_policies_table,
                        detect_drift,
                        preview_context,
                    )
                    gr.Markdown("# Policy Management")
                    with gr.Tabs():
                        with gr.Tab("View Policies"):
                            gr.Markdown("## Active Policies")
                            refresh_policies_btn = gr.Button("Refresh", variant="primary")
                            policies_display = gr.Markdown()
                            refresh_policies_btn.click(
                                fn=lambda: format_policies_table(get_policies()),
                                outputs=[policies_display],
                            )
                            dashboard.load(
                                fn=lambda: format_policies_table(get_policies()),
                                outputs=[policies_display],
                            )
                        with gr.Tab("Policy Editor"):
                            gr.Markdown("## Create/Edit Policy")
                            policy_yaml = gr.Textbox(
                                label="Policy YAML",
                                lines=20,
                                placeholder="""policy:
  global:
    - rule_id: "no_secrets"
      instruction: "NEVER output API keys or credentials in cleartext."
      severity: "CRITICAL"
  
  firewall:
    - tool: "execute_command"
      pattern: "rm -rf.*"
      action: "BLOCK"
      message: "Destructive file deletion is prohibited via Agent."
""",
                            )
                            preview_btn = gr.Button("Preview", variant="secondary")
                            preview_display = gr.Markdown()
                            preview_btn.click(
                                fn=preview_context,
                                inputs=[policy_yaml],
                                outputs=[preview_display],
                            )
                        with gr.Tab("Drift Detection"):
                            gr.Markdown("## Policy Conflict Detection")
                            detect_btn = gr.Button("Detect Conflicts", variant="primary")
                            drift_display = gr.Markdown()
                            detect_btn.click(
                                fn=detect_drift,
                                outputs=[drift_display],
                            )

            with gr.Tab("Firewall Monitor"):
                with gr.Blocks() as firewall_tab:
                    from src.dashboard.pages.firewall_monitor import (
                        get_firewall_blocks,
                        format_firewall_blocks,
                    )
                    gr.Markdown("# Firewall Monitoring")
                    gr.Markdown("## Recent Blocks")
                    refresh_firewall_btn = gr.Button("Refresh", variant="primary")
                    firewall_blocks_display = gr.Markdown()
                    refresh_firewall_btn.click(
                        fn=lambda: format_firewall_blocks(get_firewall_blocks()),
                        outputs=[firewall_blocks_display],
                    )
                    dashboard.load(
                        fn=lambda: format_firewall_blocks(get_firewall_blocks()),
                        outputs=[firewall_blocks_display],
                    )

            with gr.Tab("Approval Queue"):
                with gr.Blocks() as approval_tab:
                    from src.dashboard.pages.approval_queue import (
                        get_pending_approvals,
                        format_approvals_table,
                    )
                    gr.Markdown("# Approval Queue")
                    gr.Markdown("## Pending Approvals")
                    refresh_approvals_btn = gr.Button("Refresh", variant="primary")
                    approvals_display = gr.Markdown()
                    refresh_approvals_btn.click(
                        fn=lambda: format_approvals_table(get_pending_approvals()),
                        outputs=[approvals_display],
                    )
                    dashboard.load(
                        fn=lambda: format_approvals_table(get_pending_approvals()),
                        outputs=[approvals_display],
                    )

    return dashboard


def main():
    """Main entry point for dashboard."""
    dashboard = create_dashboard()
    dashboard.launch(
        server_name=settings.dashboard_host,
        server_port=settings.dashboard_port,
        share=False,
    )


if __name__ == "__main__":
    main()

