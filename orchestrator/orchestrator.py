"""Orchestrator — master process for the AI Employee.

Coordinates the full Perception → Reasoning → Action pipeline:
1. Watches vault/Needs_Action/ for new items (from watchers)
2. Triggers Claude Code to process items (/process-inbox)
3. Watches vault/Approved/ for human-approved actions
4. Executes approved actions via Claude Code / MCP
5. Handles scheduling (CEO briefing, daily checks)

Usage:
    python orchestrator.py
    python orchestrator.py --dry-run
"""

import argparse
import json
import logging
import shutil
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    from orchestrator.config import (
        VAULT_PATH, NEEDS_ACTION, PENDING_APPROVAL, APPROVED,
        DONE, LOGS, DRY_RUN, CLAUDE_COMMAND,
        NEEDS_ACTION_POLL, APPROVED_POLL,
        CEO_BRIEFING_DAY, CEO_BRIEFING_HOUR,
    )
except ImportError:
    from config import (
        VAULT_PATH, NEEDS_ACTION, PENDING_APPROVAL, APPROVED,
        DONE, LOGS, DRY_RUN, CLAUDE_COMMAND,
        NEEDS_ACTION_POLL, APPROVED_POLL,
        CEO_BRIEFING_DAY, CEO_BRIEFING_HOUR,
    )

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("Orchestrator")


class Orchestrator:
    """Master process coordinating the AI Employee system."""

    def __init__(self, dry_run: bool = True):
        self.dry_run = dry_run
        self._running = True
        self._processed_needs_action: set[str] = set()
        self._processed_approved: set[str] = set()
        self._last_briefing_date: str | None = None

        # Ensure dirs exist
        for d in [NEEDS_ACTION, PENDING_APPROVAL, APPROVED, DONE, LOGS]:
            d.mkdir(parents=True, exist_ok=True)

    # --- Logging ---

    def log_action(self, action_type: str, target: str, result: str, details: dict | None = None):
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "actor": "orchestrator",
            "action_type": action_type,
            "target": target,
            "result": result,
            "dry_run": self.dry_run,
        }
        if details:
            entry["details"] = details

        log_file = LOGS / f"{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"
        entries = []
        if log_file.exists():
            try:
                entries = json.loads(log_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, ValueError):
                entries = []
        entries.append(entry)
        log_file.write_text(json.dumps(entries, indent=2), encoding="utf-8")

    # --- Claude Code Integration ---

    def invoke_claude(self, prompt: str, timeout: int = 300) -> str | None:
        """Invoke Claude Code CLI with a prompt. Returns stdout or None on failure."""
        if self.dry_run:
            logger.info(f"[DRY RUN] Would invoke Claude: {prompt[:80]}...")
            return "[DRY RUN] Claude invocation skipped"

        cmd = [CLAUDE_COMMAND, "--print", "--dangerously-skip-permissions", prompt]
        logger.info(f"Invoking Claude Code: {prompt[:80]}...")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=str(VAULT_PATH.parent),  # Run from project root
            )
            if result.returncode != 0:
                logger.error(f"Claude returned non-zero: {result.stderr[:200]}")
                return None
            return result.stdout
        except subprocess.TimeoutExpired:
            logger.error(f"Claude timed out after {timeout}s")
            return None
        except FileNotFoundError:
            logger.error(f"Claude CLI not found. Is '{CLAUDE_COMMAND}' in PATH?")
            return None

    # --- Needs Action Processing ---

    def scan_needs_action(self):
        """Check for new items in Needs_Action and trigger Claude processing."""
        md_files = [f for f in NEEDS_ACTION.iterdir() if f.suffix == ".md" and f.name != ".gitkeep"]
        new_files = [f for f in md_files if f.name not in self._processed_needs_action]

        if not new_files:
            return

        logger.info(f"Found {len(new_files)} new items in Needs_Action/")

        # Trigger Claude to process inbox
        result = self.invoke_claude(
            "Run /process-inbox — process all new items in vault/Needs_Action/ folder. "
            "Triage them, create plans, and route approvals as needed."
        )

        for f in new_files:
            self._processed_needs_action.add(f.name)
            self.log_action("process_inbox", f.name, "triggered", {"claude_output": result[:200] if result else None})

    # --- Approval Processing ---

    def scan_approved(self):
        """Check for approved actions and execute them."""
        md_files = [f for f in APPROVED.iterdir() if f.suffix == ".md" and f.name != ".gitkeep"]
        new_files = [f for f in md_files if f.name not in self._processed_approved]

        if not new_files:
            return

        for f in new_files:
            logger.info(f"Processing approved action: {f.name}")
            self._processed_approved.add(f.name)

            # Read the approval file to understand what to do
            content = f.read_text(encoding="utf-8")

            # Invoke Claude to execute the approved action
            result = self.invoke_claude(
                f"An action has been approved by the human. Execute it now.\n\n"
                f"Approved file: {f.name}\n"
                f"Content:\n{content}\n\n"
                f"Execute the action described in this approval file. "
                f"After completion, move the file to vault/Done/ and update vault/Dashboard.md."
            )

            self.log_action(
                "execute_approved",
                f.name,
                "executed" if result else "failed",
                {"claude_output": result[:200] if result else None},
            )

            # Move to Done after processing
            done_path = DONE / f.name
            if not self.dry_run:
                shutil.move(str(f), str(done_path))
            else:
                logger.info(f"[DRY RUN] Would move {f.name} to Done/")

    # --- Scheduling ---

    def check_scheduled_tasks(self):
        """Check if any scheduled tasks should run."""
        now = datetime.now()
        day_name = now.strftime("%A").lower()
        today_str = now.strftime("%Y-%m-%d")

        # CEO Briefing — Sunday evening
        if (
            day_name == CEO_BRIEFING_DAY
            and now.hour >= CEO_BRIEFING_HOUR
            and self._last_briefing_date != today_str
        ):
            logger.info("Triggering scheduled CEO Briefing...")
            result = self.invoke_claude(
                "Run /ceo-briefing — generate the weekly CEO briefing report. "
                "Analyze this week's completed tasks, financials, and pending items."
            )
            self._last_briefing_date = today_str
            self.log_action("ceo_briefing", today_str, "triggered", {"scheduled": True})

    # --- Main Loop ---

    def run(self):
        """Main orchestrator loop."""
        logger.info(f"Orchestrator started (dry_run={self.dry_run})")
        logger.info(f"Vault: {VAULT_PATH}")
        logger.info(f"Watching: Needs_Action/ (every {NEEDS_ACTION_POLL}s), Approved/ (every {APPROVED_POLL}s)")

        # Run watchers in separate threads
        def needs_action_loop():
            while self._running:
                try:
                    self.scan_needs_action()
                except Exception as e:
                    logger.error(f"Error scanning Needs_Action: {e}", exc_info=True)
                time.sleep(NEEDS_ACTION_POLL)

        def approved_loop():
            while self._running:
                try:
                    self.scan_approved()
                except Exception as e:
                    logger.error(f"Error scanning Approved: {e}", exc_info=True)
                time.sleep(APPROVED_POLL)

        def scheduler_loop():
            while self._running:
                try:
                    self.check_scheduled_tasks()
                except Exception as e:
                    logger.error(f"Error in scheduler: {e}", exc_info=True)
                time.sleep(60)  # Check every minute

        threads = [
            threading.Thread(target=needs_action_loop, name="needs-action", daemon=True),
            threading.Thread(target=approved_loop, name="approved", daemon=True),
            threading.Thread(target=scheduler_loop, name="scheduler", daemon=True),
        ]

        for t in threads:
            t.start()

        try:
            while self._running:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Orchestrator shutting down...")
            self._running = False

        for t in threads:
            t.join(timeout=5)

        logger.info("Orchestrator stopped")


def main():
    parser = argparse.ArgumentParser(description="AI Employee Orchestrator")
    parser.add_argument("--dry-run", action="store_true", default=DRY_RUN, help="Run without executing real actions")
    parser.add_argument("--no-dry-run", action="store_true", help="Disable dry-run mode")
    args = parser.parse_args()

    dry_run = args.dry_run and not args.no_dry_run
    orchestrator = Orchestrator(dry_run=dry_run)
    orchestrator.run()


if __name__ == "__main__":
    main()
