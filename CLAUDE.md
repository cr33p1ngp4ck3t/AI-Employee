# AI Employee Project

## What This Is
A Personal AI Employee (Digital FTE) built for the Panaversity Hackathon 0. An autonomous agent system that monitors email, files, WhatsApp, and finances — reasons with Claude Code — and acts via MCP servers with human-in-the-loop safety.

## Architecture
- **Vault** (`vault/`): Obsidian-based dashboard and long-term memory
- **Watchers** (`watchers/`): Python daemon scripts monitoring Gmail, filesystem, WhatsApp, finances
- **Orchestrator** (`orchestrator/`): Master process coordinating perception → reasoning → action
- **MCP Servers** (`mcp_servers/`): External action handlers (email, Odoo ERP)
- **Agent Skills** (`.claude/commands/`): Claude Code slash commands — ALL AI functionality
- **Ralph Wiggum** (`.claude/hooks/`): Stop hook for autonomous multi-step task completion

## Key Vault Folders
| Folder | Purpose |
|--------|---------|
| `vault/Inbox/` | Drop folder for file watcher |
| `vault/Needs_Action/` | Items watchers detected, awaiting Claude processing |
| `vault/Plans/` | Claude-generated action plans |
| `vault/In_Progress/` | Tasks actively being worked on (Ralph Wiggum) |
| `vault/Pending_Approval/` | Actions requiring human approval |
| `vault/Approved/` | Human-approved actions ready to execute |
| `vault/Rejected/` | Rejected actions with feedback |
| `vault/Done/` | Completed items (archive) |
| `vault/Logs/` | JSON audit logs |
| `vault/Briefings/` | CEO Briefing reports |
| `vault/Accounting/` | Transaction data and financial audits |
| `vault/Invoices/` | Generated invoices |

## Available Skills
- `/process-inbox` — Triage items in Needs_Action, create plans, handle approvals
- `/plan-task` — Create a structured plan for any task
- `/ceo-briefing` — Generate weekly autonomous business audit report
- `/audit-finances` — Analyze transactions, flag anomalies, subscription review
- `/post-linkedin` — Draft LinkedIn business content for approval
- `/post-social` — Draft Facebook/Instagram/Twitter posts for approval
- `/ralph-loop` — Start autonomous multi-step task (loops until complete)

## MCP Servers
- **email-mcp** (`mcp_servers/email-mcp/`): Gmail — send, draft, search emails
- **odoo-mcp** (`mcp_servers/odoo-mcp/`): Odoo ERP — invoices, partners, accounting (draft-only)

## Rules
- Always read `vault/Company_Handbook.md` before taking actions
- Sensitive actions go to `vault/Pending_Approval/`, never auto-execute
- Log all actions to `vault/Logs/` as JSON
- Refer to `vault/Business_Goals.md` for current objectives
- Odoo operations are always draft-only — human posts invoices
- DRY_RUN=true by default — set to false for real actions
