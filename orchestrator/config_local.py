"""Local-specific configuration for the AI Employee Orchestrator.

Local agent rules:
- Processes APPROVED actions (send emails, post invoices, etc.)
- Handles WhatsApp (session is local-only)
- Handles payments and banking
- Owns Dashboard.md (single-writer rule)
- Merges Cloud updates into Dashboard
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Vault paths
VAULT_PATH = Path(os.getenv("VAULT_PATH", "X:/ai-employee/vault"))
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
PENDING_APPROVAL = VAULT_PATH / "Pending_Approval"
APPROVED = VAULT_PATH / "Approved"
REJECTED = VAULT_PATH / "Rejected"
DONE = VAULT_PATH / "Done"
PLANS = VAULT_PATH / "Plans"
IN_PROGRESS = VAULT_PATH / "In_Progress" / "local"  # Local claims here
LOGS = VAULT_PATH / "Logs"
BRIEFINGS = VAULT_PATH / "Briefings"

# Agent zone
AGENT_ZONE = "local"
CLOUD_DRAFT_ONLY = False

# Processing
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
CLAUDE_COMMAND = "claude"

# Scheduling — Local handles approval-triggered tasks
CEO_BRIEFING_DAY = "sunday"
CEO_BRIEFING_HOUR = 21
DAILY_CHECK_HOUR = 8

# Rate limits
MAX_EMAILS_PER_HOUR = 20
MAX_PAYMENTS_PER_HOUR = 3

# Polling intervals
NEEDS_ACTION_POLL = 30  # Local also processes inbox (when online)
APPROVED_POLL = 15  # Local processes approvals

# Local-specific: full permissions
ALLOWED_ACTIONS = [
    "email_send",
    "email_draft",
    "email_triage",
    "payment_execute",
    "whatsapp_send",
    "social_post",
    "social_draft",
    "invoice_post",
    "invoice_draft",
    "report_generate",
    "plan_create",
    "file_delete",
]

BLOCKED_ACTIONS = []  # Local can do everything (with HITL for sensitive ops)
