"""Base watcher pattern for the AI Employee's perception layer.

All watchers inherit from BaseWatcher and implement:
- check_for_updates() -> list of new items
- create_action_file(item) -> Path to the .md file created in vault/Needs_Action/
"""

import time
import logging
import json
from pathlib import Path
from abc import ABC, abstractmethod
from datetime import datetime, timezone


class BaseWatcher(ABC):
    def __init__(self, vault_path: str, check_interval: int = 60):
        self.vault_path = Path(vault_path)
        self.needs_action = self.vault_path / "Needs_Action"
        self.logs_dir = self.vault_path / "Logs"
        self.check_interval = check_interval
        self.logger = logging.getLogger(self.__class__.__name__)

        # Ensure target directories exist
        self.needs_action.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    @abstractmethod
    def check_for_updates(self) -> list:
        """Return list of new items to process."""
        pass

    @abstractmethod
    def create_action_file(self, item) -> Path:
        """Create .md file in Needs_Action folder. Return the file path."""
        pass

    def log_action(self, action_type: str, target: str, result: str, details: dict | None = None):
        """Write a JSON audit log entry."""
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "watcher": self.__class__.__name__,
            "action_type": action_type,
            "target": target,
            "result": result,
        }
        if details:
            entry["details"] = details

        log_file = self.logs_dir / f"{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"

        # Append to daily log file
        entries = []
        if log_file.exists():
            try:
                entries = json.loads(log_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, ValueError):
                entries = []
        entries.append(entry)
        log_file.write_text(json.dumps(entries, indent=2), encoding="utf-8")

    def run(self):
        """Main loop — poll for updates at check_interval."""
        self.logger.info(f"Starting {self.__class__.__name__} (interval: {self.check_interval}s)")
        while True:
            try:
                items = self.check_for_updates()
                for item in items:
                    filepath = self.create_action_file(item)
                    self.logger.info(f"Created action file: {filepath.name}")
                    self.log_action("create_action_file", str(filepath), "success")
                if items:
                    self.logger.info(f"Processed {len(items)} new items")
            except KeyboardInterrupt:
                self.logger.info("Watcher stopped by user")
                break
            except Exception as e:
                self.logger.error(f"Error in watcher loop: {e}", exc_info=True)
                self.log_action("error", str(e), "failure")
            time.sleep(self.check_interval)
