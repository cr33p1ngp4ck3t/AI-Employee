"""Watchdog — health monitor for AI Employee processes.

Monitors critical processes and restarts them if they crash.
Alerts the human via vault action file if repeated failures occur.

Usage:
    python watchdog.py
    python watchdog.py --config ecosystem.config.js
"""

import argparse
import json
import logging
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("Watchdog")

# Default process definitions
PROCESSES = {
    "orchestrator": {
        "command": ["python", "orchestrator/orchestrator.py", "--dry-run"],
        "cwd": "X:/ai-employee",
        "max_restarts": 10,
        "restart_delay": 5,
    },
    "gmail_watcher": {
        "command": ["python", "watchers/gmail_watcher.py", "--vault-path", "./vault", "--credentials", "./watchers/credentials.json"],
        "cwd": "X:/ai-employee",
        "max_restarts": 10,
        "restart_delay": 10,
    },
    "file_watcher": {
        "command": ["python", "watchers/filesystem_watcher.py", "--vault-path", "./vault"],
        "cwd": "X:/ai-employee",
        "max_restarts": 10,
        "restart_delay": 5,
    },
    "finance_watcher": {
        "command": ["python", "watchers/finance_watcher.py", "--vault-path", "./vault"],
        "cwd": "X:/ai-employee",
        "max_restarts": 10,
        "restart_delay": 5,
    },
}

VAULT_PATH = Path("X:/ai-employee/vault")
LOGS_DIR = VAULT_PATH / "Logs"
NEEDS_ACTION = VAULT_PATH / "Needs_Action"


class ProcessMonitor:
    """Monitors a single process."""

    def __init__(self, name: str, config: dict):
        self.name = name
        self.command = config["command"]
        self.cwd = config.get("cwd", ".")
        self.max_restarts = config.get("max_restarts", 10)
        self.restart_delay = config.get("restart_delay", 5)
        self.restart_count = 0
        self.process: subprocess.Popen | None = None
        self.last_start: datetime | None = None

    def start(self):
        """Start the process."""
        if self.process and self.process.poll() is None:
            return  # Already running

        logger.info(f"Starting {self.name}: {' '.join(self.command)}")
        try:
            self.process = subprocess.Popen(
                self.command,
                cwd=self.cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.last_start = datetime.now(timezone.utc)
            logger.info(f"{self.name} started (PID: {self.process.pid})")
        except Exception as e:
            logger.error(f"Failed to start {self.name}: {e}")

    def is_running(self) -> bool:
        """Check if the process is still running."""
        if not self.process:
            return False
        return self.process.poll() is None

    def restart(self) -> bool:
        """Restart the process. Returns False if max restarts exceeded."""
        if self.restart_count >= self.max_restarts:
            logger.error(f"{self.name} exceeded max restarts ({self.max_restarts})")
            return False

        self.restart_count += 1
        logger.warning(f"Restarting {self.name} (attempt {self.restart_count}/{self.max_restarts})")
        time.sleep(self.restart_delay)
        self.start()
        return True

    def stop(self):
        """Stop the process."""
        if self.process and self.process.poll() is None:
            logger.info(f"Stopping {self.name} (PID: {self.process.pid})")
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()


class Watchdog:
    """Health monitor for all AI Employee processes."""

    def __init__(self, processes: dict):
        self.monitors = {name: ProcessMonitor(name, config) for name, config in processes.items()}

    def log_event(self, event_type: str, process_name: str, details: dict | None = None):
        """Write event to vault logs."""
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "actor": "watchdog",
            "event": event_type,
            "process": process_name,
        }
        if details:
            entry["details"] = details

        log_file = LOGS_DIR / f"{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"
        entries = []
        if log_file.exists():
            try:
                entries = json.loads(log_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, ValueError):
                entries = []
        entries.append(entry)
        log_file.write_text(json.dumps(entries, indent=2), encoding="utf-8")

    def alert_human(self, process_name: str, reason: str):
        """Create a Needs_Action file to alert the human about a critical issue."""
        NEEDS_ACTION.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        content = f"""---
type: system_alert
source: watchdog
process: {process_name}
received: {timestamp}
priority: urgent
status: pending
---

## System Alert — Process Failure

**Process**: {process_name}
**Reason**: {reason}
**Time**: {timestamp}

## Suggested Actions
- [ ] Check process logs for errors
- [ ] Verify configuration and credentials
- [ ] Restart manually if needed
- [ ] Investigate root cause
"""
        filepath = NEEDS_ACTION / f"SYSTEM_ALERT_{process_name}_{date_str}.md"
        filepath.write_text(content, encoding="utf-8")
        logger.error(f"ALERT: Created human alert for {process_name}: {reason}")

    def run(self):
        """Main watchdog loop."""
        logger.info(f"Watchdog started — monitoring {len(self.monitors)} processes")

        # Start all processes
        for monitor in self.monitors.values():
            monitor.start()

        try:
            while True:
                for name, monitor in self.monitors.items():
                    if not monitor.is_running():
                        exit_code = monitor.process.returncode if monitor.process else "unknown"
                        logger.warning(f"{name} is down (exit code: {exit_code})")
                        self.log_event("process_down", name, {"exit_code": exit_code})

                        if not monitor.restart():
                            self.alert_human(name, f"Exceeded max restarts ({monitor.max_restarts}). Exit code: {exit_code}")
                            self.log_event("max_restarts_exceeded", name)
                        else:
                            self.log_event("process_restarted", name, {"attempt": monitor.restart_count})

                time.sleep(30)  # Check every 30 seconds
        except KeyboardInterrupt:
            logger.info("Watchdog shutting down...")
            for monitor in self.monitors.values():
                monitor.stop()
            logger.info("All processes stopped")


def main():
    parser = argparse.ArgumentParser(description="AI Employee Watchdog — Health Monitor")
    parser.add_argument("--no-gmail", action="store_true", help="Skip Gmail watcher")
    parser.add_argument("--no-finance", action="store_true", help="Skip Finance watcher")
    args = parser.parse_args()

    processes = dict(PROCESSES)
    if args.no_gmail:
        processes.pop("gmail_watcher", None)
    if args.no_finance:
        processes.pop("finance_watcher", None)

    watchdog = Watchdog(processes)
    watchdog.run()


if __name__ == "__main__":
    main()
