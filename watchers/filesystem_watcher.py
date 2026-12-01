"""File System Watcher — monitors a drop folder for new files.

Watches a configurable folder (default: vault/Inbox/) for new files.
When a file is dropped in, creates a metadata .md in vault/Needs_Action/.

Usage:
    python filesystem_watcher.py --vault-path /path/to/vault
    python filesystem_watcher.py --vault-path /path/to/vault --watch-dir /path/to/watch
"""

import argparse
import logging
import shutil
from pathlib import Path
from datetime import datetime, timezone

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from base_watcher import BaseWatcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)


class DropFolderHandler(FileSystemEventHandler):
    """Handles file creation events in the watch directory."""

    def __init__(self, watcher: "FileSystemWatcher"):
        self.watcher = watcher

    def on_created(self, event):
        if event.is_directory:
            return
        source = Path(event.src_path)
        # Skip hidden files and .gitkeep
        if source.name.startswith("."):
            return
        self.watcher.logger.info(f"New file detected: {source.name}")
        self.watcher.create_action_file({"path": source, "name": source.name})


class FileSystemWatcher(BaseWatcher):
    """Watches a folder for new file drops and creates action files."""

    def __init__(self, vault_path: str, watch_dir: str | None = None):
        super().__init__(vault_path, check_interval=0)  # Event-driven, no polling
        self.watch_dir = Path(watch_dir) if watch_dir else self.vault_path / "Inbox"
        self.watch_dir.mkdir(parents=True, exist_ok=True)

    def check_for_updates(self) -> list:
        # Not used — this watcher is event-driven via watchdog
        return []

    def create_action_file(self, item) -> Path:
        source: Path = item["path"]
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        safe_name = source.stem.replace(" ", "_")

        # Copy file to Needs_Action for processing
        dest_file = self.needs_action / f"FILE_{safe_name}{source.suffix}"
        if source.exists():
            shutil.copy2(source, dest_file)

        # Create metadata .md
        content = f"""---
type: file_drop
original_name: {source.name}
size: {source.stat().st_size if source.exists() else 'unknown'}
received: {timestamp}
priority: normal
status: pending
---

## File Dropped for Processing

- **File**: {source.name}
- **Location**: {dest_file}
- **Size**: {source.stat().st_size if source.exists() else 'unknown'} bytes

## Suggested Actions
- [ ] Review file contents
- [ ] Categorize and file appropriately
- [ ] Process if actionable
"""
        md_path = self.needs_action / f"FILE_{safe_name}.md"
        md_path.write_text(content, encoding="utf-8")
        self.log_action("file_detected", source.name, "success", {"size": source.stat().st_size if source.exists() else 0})
        return md_path

    def run(self):
        """Run the watchdog observer (event-driven, not polling)."""
        self.logger.info(f"Watching folder: {self.watch_dir}")
        handler = DropFolderHandler(self)
        observer = Observer()
        observer.schedule(handler, str(self.watch_dir), recursive=False)
        observer.start()
        try:
            import time
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("File watcher stopped by user")
        finally:
            observer.stop()
            observer.join()


def main():
    parser = argparse.ArgumentParser(description="File System Watcher for AI Employee")
    parser.add_argument("--vault-path", required=True, help="Path to the Obsidian vault")
    parser.add_argument("--watch-dir", default=None, help="Directory to watch (default: vault/Inbox)")
    args = parser.parse_args()

    watcher = FileSystemWatcher(args.vault_path, args.watch_dir)
    watcher.run()


if __name__ == "__main__":
    main()
