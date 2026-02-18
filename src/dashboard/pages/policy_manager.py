"""Policy management page for Gradio dashboard."""

import gradio as gr
import yaml
import json
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from src.config.database import get_db_context
from src.models.policy import Policy, PolicyScope, PolicyPriority
from src.core.policy_storage import PolicyStorageService


def get_policies() -> List[Dict[str, Any]]:
    """Get all policies.

    Returns:
        List of policy dictionaries
    """
    with get_db_context() as db:
        policies = db.query(Policy).filter(Policy.is_active == True).all()

        result = []
        for policy in policies:
            result.append({
                "id": policy.id,
                "scope": policy.scope.value if policy.scope else "",
                "priority": policy.priority.value if policy.priority else "",
                "version": policy.version,
                "content": policy.content,
            })

        return result


def format_policies_table(policies: List[Dict[str, Any]]) -> str:
    """Format policies as a table.

    Args:
        policies: List of policy dictionaries

    Returns:
        Formatted table string
    """
    if not policies:
        return "No policies found."

    headers = ["ID", "Scope", "Priority", "Version"]
    rows = []

    for policy in policies:
        rows.append([
            str(policy.get("id", "")),
            policy.get("scope", ""),
            policy.get("priority", ""),
            str(policy.get("version", "")),
        ])

    table = "| " + " | ".join(headers) + " |\n"
    table += "| " + " | ".join(["---"] * len(headers)) + " |\n"

    for row in rows:
        table += "| " + " | ".join(row) + " |\n"

    return table


def detect_drift() -> str:
    """Detect policy drift.

    Returns:
        Drift detection results
    """
    storage_service = PolicyStorageService()
    conflicts = storage_service.detect_conflicts()

    if not conflicts:
        return "No conflicts detected."

    result = "## Policy Conflicts Detected\n\n"
    for conflict in conflicts:
        result += f"- **Conflict**: {conflict.conflict_type}\n"
        result += f"  - Policy 1 (ID: {conflict.policy1.id}): {conflict.policy1.scope.value}\n"
        result += f"  - Policy 2 (ID: {conflict.policy2.id}): {conflict.policy2.scope.value}\n"
        result += f"  - Description: {conflict.description}\n\n"

    return result


def preview_context(policy_yaml: str) -> str:
    """Preview compiled context from policy YAML.

    Args:
        policy_yaml: Policy YAML string

    Returns:
        Preview markdown
    """
    try:
        policy_dict = yaml.safe_load(policy_yaml)
        if not policy_dict:
            return "Invalid YAML"

        # Format as markdown preview
        result = "# Policy Preview\n\n"

        if "global" in policy_dict:
            result += "## Global Rules\n\n"
            for rule in policy_dict["global"]:
                if isinstance(rule, dict):
                    instruction = rule.get("instruction", "")
                    severity = rule.get("severity", "")
                    result += f"- **{severity}**: {instruction}\n"

        if "firewall" in policy_dict:
            result += "\n## Firewall Rules\n\n"
            for rule in policy_dict["firewall"]:
                if isinstance(rule, dict):
                    tool = rule.get("tool", "")
                    action = rule.get("action", "")
                    pattern = rule.get("pattern", "")
                    result += f"- **{tool}** ({action}): {pattern}\n"

        return result
    except Exception as e:
        return f"Error parsing YAML: {str(e)}"


def create_policy_manager_page() -> gr.Blocks:
    """Create policy manager page.

    Returns:
        Gradio Blocks interface
    """
    with gr.Blocks() as page:
        gr.Markdown("# Policy Management")

        with gr.Tabs():
            with gr.Tab("View Policies"):
                gr.Markdown("## Active Policies")
                refresh_btn = gr.Button("Refresh", variant="primary")
                policies_display = gr.Markdown()

                refresh_btn.click(
                    fn=lambda: format_policies_table(get_policies()),
                    outputs=[policies_display],
                )

                page.load(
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

    return page

