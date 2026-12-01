# Personal AI Employee — Digital FTE

> Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.

A fully autonomous AI Employee built for the [Panaversity Hackathon 0](https://agentfactory.panaversity.org). This system monitors your email, WhatsApp, finances, and file drops — reasons with Claude Code — and acts via MCP servers, all with human-in-the-loop safety for sensitive operations.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    EXTERNAL SOURCES                              │
│     Gmail    │    WhatsApp     │    Bank Files    │   File Drops │
└──────┬───────┴───────┬─────────┴────────┬─────────┴──────┬──────┘
       │               │                  │                │
       ▼               ▼                  ▼                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    PERCEPTION LAYER (Python Watchers)            │
│  Gmail Watcher │ WhatsApp Watcher │ Finance Watcher │ File Watch│
└───────────────────────────┬─────────────────────────────────────┘
                            │ Creates .md files
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    OBSIDIAN VAULT (Local Markdown)               │
│  Needs_Action/ │ Plans/ │ Pending_Approval/ │ Done/ │ Logs/     │
│  Dashboard.md  │ Company_Handbook.md  │ Business_Goals.md       │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    REASONING LAYER (Claude Code)                 │
│  Agent Skills: /process-inbox │ /plan-task │ /ceo-briefing      │
│  /audit-finances │ /post-linkedin │ /post-social │ /ralph-loop  │
└──────────┬────────────────────────────────────┬─────────────────┘
           │                                    │
           ▼                                    ▼
┌────────────────────────┐    ┌──────────────────────────────────┐
│  HUMAN-IN-THE-LOOP     │    │    ACTION LAYER (MCP Servers)    │
│  Review → Approve/     │───▶│  Email MCP (Gmail send/draft)   │
│  Reject in Obsidian    │    │  Odoo MCP (ERP, draft-only)     │
└────────────────────────┘    └──────────────────────────────────┘
```

## Features

### Perception (Watchers)
- **Gmail Watcher** — Polls for unread important emails, classifies priority
- **File System Watcher** — Monitors drop folder for new files
- **WhatsApp Watcher** — Playwright-based automation with keyword filtering
- **Finance Watcher** — Processes bank CSV/JSON exports, detects subscriptions

### Reasoning (Agent Skills)
- `/process-inbox` — Triages items, creates plans, routes approvals
- `/plan-task` — Structured task planning with Company Handbook rules
- `/ceo-briefing` — Weekly autonomous business audit report
- `/audit-finances` — Transaction analysis, anomaly detection, subscription review
- `/post-linkedin` — LinkedIn business content drafting
- `/post-social` — Facebook/Instagram/Twitter post drafting
- `/ralph-loop` — Autonomous multi-step task completion (Ralph Wiggum pattern)

### Action (MCP Servers)
- **Email MCP** — Send, draft, search Gmail (4 tools)
- **Odoo MCP** — Invoices, partners, account balances (5 tools, draft-only)

### Safety
- **Human-in-the-loop** — Sensitive actions write to `Pending_Approval/`, execute only after human moves to `Approved/`
- **DRY_RUN mode** — Enabled by default, prevents real actions during development
- **Audit logging** — Every action logged to `vault/Logs/` as JSON
- **Permission boundaries** — Defined in `Company_Handbook.md`

### Cloud Deployment (Platinum)
- Oracle Cloud Free Tier (Ampere A1 Flex)
- Work-zone split: Cloud = drafts only, Local = approvals + execution
- Git-based vault sync with claim-by-move and single-writer rules
- Systemd services for always-on operation

## Quick Start

### Prerequisites
- Python 3.13+, Node.js 24+, Claude Code
- [Obsidian](https://obsidian.md) (open `vault/` as a vault)

### Setup
```bash
# Clone and install
git clone <repo-url> && cd ai-employee

# Python watchers
cd watchers && uv sync && cd ..

# MCP servers
cd mcp_servers/email-mcp && npm install && cd ../..
cd mcp_servers/odoo-mcp && npm install && cd ../..

# Copy and edit environment
cp .env.example .env

# Start Odoo (requires Docker)
docker compose up -d

# Start all processes with PM2
pm2 start ecosystem.config.js
```

### Gmail Setup
1. Create Google Cloud project → enable Gmail API → create OAuth credentials
2. Save `credentials.json` to `watchers/`
3. Run `python watchers/gmail_watcher.py --vault-path ./vault --credentials ./watchers/credentials.json`
4. Authorize in browser (first time only)

## Project Structure

```
ai-employee/
├── .claude/commands/     # 7 Agent Skills (all AI functionality)
├── .claude/hooks/        # Ralph Wiggum stop hook
├── vault/                # Obsidian vault (12 workflow folders)
├── watchers/             # Python watcher scripts (5 watchers)
├── orchestrator/         # Master process + watchdog + configs
├── mcp_servers/          # Email MCP + Odoo MCP
├── deploy/               # Cloud deployment (OCI scripts, systemd)
├── docker-compose.yml    # Odoo 19 + PostgreSQL
├── ecosystem.config.js   # PM2 process management
└── CLAUDE.md             # Claude Code project instructions
```

## Tier Completion

| Tier | Status | Key Deliverables |
|------|--------|-----------------|
| Bronze | Done | Vault + 3 watchers + 4 Agent Skills |
| Silver | Done | WhatsApp + Email MCP + Orchestrator + LinkedIn + PM2 |
| Gold | Done | Ralph Wiggum + Odoo + Social + Finance + CEO Briefing + Watchdog |
| Platinum | Done (code) | Cloud scripts + work-zones + vault sync (VM pending OCI capacity) |

## Security
- Credentials stored in `.env` (gitignored)
- OAuth tokens never committed
- WhatsApp sessions local-only
- Cloud agent restricted to drafts — no payments, no sends
- All actions require HITL for: new contacts, payments > $100, social DMs, file deletion

## Tech Stack
- **Brain**: Claude Code (reasoning engine)
- **Memory/GUI**: Obsidian (local Markdown vault)
- **Senses**: Python watchers (Gmail API, Playwright, watchdog)
- **Hands**: MCP servers (Gmail, Odoo JSON-RPC)
- **Persistence**: Ralph Wiggum stop hook pattern
- **Orchestration**: Python orchestrator + PM2 + systemd
- **ERP**: Odoo 19 Community (Docker)

---

Built by Anas K for the Panaversity Personal AI Employee Hackathon 0.
