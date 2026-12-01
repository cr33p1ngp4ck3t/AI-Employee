"""Cloud-specific configuration for the AI Employee Orchestrator.

Cloud agent rules:
- DRAFT ONLY — never send/post directly
- Email: create drafts, triage, classify
- Social: draft posts, write to Pending_Approval
- Odoo: create draft invoices only
- NO payments, NO WhatsApp, NO final sends
- Write updates to vault/Updates/ for Local to merge
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Vault paths
VAULT_PATH = Path(os.getenv("VAULT_PATH", "/home/ubuntu/ai-employee/vault"))
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
PENDING_APPROVAL = VAULT_PATH / "Pending_Approval"
APPROVED = VAULT_PATH / "Approved"
REJECTED = VAULT_PATH / "Rejected"
DONE = VAULT_PATH / "Done"
PLANS = VAULT_PATH / "Plans"
IN_PROGRESS = VAULT_PATH / "In_Progress" / "cloud"  # Cloud claims here
LOGS = VAULT_PATH / "Logs"
BRIEFINGS = VAULT_PATH / "Briefings"

# Agent zone
AGENT_ZONE = "cloud"
CLOUD_DRAFT_ONLY = True

# Processing
DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"
CLAUDE_COMMAND = "claude"

# Scheduling — cloud handles scheduled drafts
CEO_BRIEFING_DAY = "sunday"
CEO_BRIEFING_HOUR = 21
DAILY_CHECK_HOUR = 8

# Rate limits — cloud is more restrictive
MAX_EMAILS_PER_HOUR = 10  # Drafts only
MAX_PAYMENTS_PER_HOUR = 0  # Cloud NEVER touches payments

# Polling intervals
NEEDS_ACTION_POLL = 30
APPROVED_POLL = 0  # Cloud does NOT process approvals — that's Local's job

# Cloud-specific: what this agent CAN do
ALLOWED_ACTIONS = [
    "email_draft",
    "email_triage",
    "social_draft",
    "invoice_draft",
    "report_generate",
    "plan_create",
]

# Cloud-specific: what this agent CANNOT do
BLOCKED_ACTIONS = [
    "email_send",
    "payment_execute",
    "whatsapp_send",
    "social_post",
    "invoice_post",
    "file_delete",
]
