"""Configuration for the AI Employee Orchestrator."""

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
IN_PROGRESS = VAULT_PATH / "In_Progress"
LOGS = VAULT_PATH / "Logs"
BRIEFINGS = VAULT_PATH / "Briefings"

# Processing
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
CLAUDE_COMMAND = "claude"  # Claude Code CLI command

# Scheduling
CEO_BRIEFING_DAY = "sunday"  # Day of week for CEO briefing
CEO_BRIEFING_HOUR = 21  # 9 PM
DAILY_CHECK_HOUR = 8  # 8 AM daily inbox check

# Rate limits (max actions per hour)
MAX_EMAILS_PER_HOUR = 10
MAX_PAYMENTS_PER_HOUR = 3

# Polling intervals (seconds)
NEEDS_ACTION_POLL = 30
APPROVED_POLL = 15
