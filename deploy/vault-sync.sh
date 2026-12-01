#!/bin/bash
# Vault Sync — Git-based Cloud ↔ Local synchronization
#
# Rules:
#   1. Cloud writes to vault/ (drafts, Needs_Action, Plans, Pending_Approval)
#   2. Local writes to vault/ (approvals, Dashboard, final sends)
#   3. Claim-by-move: first agent to move file to In_Progress/<agent>/ owns it
#   4. Single-writer: Dashboard.md is Local-only
#   5. Secrets (.env, tokens, sessions) NEVER sync
#
# Usage:
#   This script runs in a loop, syncing every 60 seconds.
#   On cloud: deploy/vault-sync.sh
#   On local: deploy/vault-sync.sh (from Git Bash or WSL)

set -euo pipefail

REPO_DIR="${REPO_DIR:-$HOME/ai-employee}"
SYNC_INTERVAL="${SYNC_INTERVAL:-60}"
AGENT_ZONE="${AGENT_ZONE:-cloud}"  # "cloud" or "local"

cd "$REPO_DIR"

log() {
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] [vault-sync] $1"
}

sync_once() {
    # Pull remote changes first
    if ! git pull --rebase --autostash origin main 2>/dev/null; then
        log "WARNING: Pull failed, attempting merge..."
        git stash
        git pull origin main || true
        git stash pop || true
    fi

    # Stage vault changes (only markdown and json — no secrets)
    git add vault/*.md vault/**/*.md vault/**/*.json 2>/dev/null || true

    # Check if there's anything to commit
    if git diff --cached --quiet 2>/dev/null; then
        return 0  # Nothing to sync
    fi

    # Commit with agent zone label
    git commit -m "vault-sync [$AGENT_ZONE]: $(date -u +%Y-%m-%dT%H:%M:%SZ)" \
        --author="AI Employee ($AGENT_ZONE) <ai-employee@local>" \
        2>/dev/null || true

    # Push
    if git push origin main 2>/dev/null; then
        log "Synced vault changes to remote"
    else
        log "WARNING: Push failed — will retry next cycle"
    fi
}

log "Starting vault sync loop (zone=$AGENT_ZONE, interval=${SYNC_INTERVAL}s)"

while true; do
    sync_once
    sleep "$SYNC_INTERVAL"
done
