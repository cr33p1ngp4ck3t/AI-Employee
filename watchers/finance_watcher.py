"""Finance Watcher — monitors bank transactions and financial data.

Watches for new transaction files (CSV, JSON) dropped into vault/Accounting/
and processes them into structured markdown for Claude to analyze.

This watcher can also be configured to poll a banking API if available.

Usage:
    python finance_watcher.py --vault-path /path/to/vault
    python finance_watcher.py --vault-path /path/to/vault --watch-dir /path/to/bank/exports
"""

import argparse
import csv
import json
import logging
from pathlib import Path
from datetime import datetime, timezone

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from base_watcher import BaseWatcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)

# Known subscription patterns for auto-detection
SUBSCRIPTION_PATTERNS = {
    "netflix.com": "Netflix",
    "spotify.com": "Spotify",
    "adobe.com": "Adobe Creative Cloud",
    "notion.so": "Notion",
    "slack.com": "Slack",
    "github.com": "GitHub",
    "openai.com": "OpenAI",
    "anthropic.com": "Anthropic",
    "aws.amazon": "AWS",
    "google cloud": "Google Cloud",
    "digitalocean": "DigitalOcean",
    "heroku": "Heroku",
    "vercel": "Vercel",
    "cloudflare": "Cloudflare",
    "zoom.us": "Zoom",
    "microsoft": "Microsoft 365",
    "dropbox": "Dropbox",
    "figma": "Figma",
    "canva": "Canva",
    "grammarly": "Grammarly",
}


class TransactionFileHandler(FileSystemEventHandler):
    """Handles new transaction files dropped into the accounting folder."""

    def __init__(self, watcher: "FinanceWatcher"):
        self.watcher = watcher

    def on_created(self, event):
        if event.is_directory:
            return
        source = Path(event.src_path)
        if source.suffix.lower() in [".csv", ".json"]:
            self.watcher.logger.info(f"New transaction file: {source.name}")
            self.watcher.process_transaction_file(source)


class FinanceWatcher(BaseWatcher):
    """Watches for bank transaction files and creates financial action items."""

    def __init__(self, vault_path: str, watch_dir: str | None = None):
        super().__init__(vault_path, check_interval=0)  # Event-driven
        self.accounting_dir = self.vault_path / "Accounting"
        self.watch_dir = Path(watch_dir) if watch_dir else self.accounting_dir
        self.watch_dir.mkdir(parents=True, exist_ok=True)

    def check_for_updates(self) -> list:
        # Event-driven via watchdog
        return []

    def create_action_file(self, item) -> Path:
        # Implemented via process_transaction_file
        return Path()

    def process_transaction_file(self, filepath: Path):
        """Process a CSV or JSON transaction file."""
        if filepath.suffix.lower() == ".csv":
            transactions = self._parse_csv(filepath)
        elif filepath.suffix.lower() == ".json":
            transactions = self._parse_json(filepath)
        else:
            return

        if not transactions:
            self.logger.warning(f"No transactions found in {filepath.name}")
            return

        # Analyze transactions
        flagged = []
        subscriptions = []
        total_income = 0.0
        total_expenses = 0.0

        for txn in transactions:
            amount = float(txn.get("amount", 0))
            description = txn.get("description", "").lower()

            if amount > 0:
                total_income += amount
            else:
                total_expenses += abs(amount)

            # Flag large transactions
            if abs(amount) > 500:
                flagged.append(txn)

            # Detect subscriptions
            for pattern, name in SUBSCRIPTION_PATTERNS.items():
                if pattern in description:
                    subscriptions.append({"name": name, "amount": abs(amount), "date": txn.get("date", "")})
                    break

        # Create summary in Accounting/
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        summary = f"""---
type: transaction_import
source_file: {filepath.name}
imported: {timestamp}
transaction_count: {len(transactions)}
total_income: {total_income:.2f}
total_expenses: {total_expenses:.2f}
flagged_count: {len(flagged)}
---

# Transaction Import — {date_str}

## Summary
- **Transactions**: {len(transactions)}
- **Income**: ${total_income:,.2f}
- **Expenses**: ${total_expenses:,.2f}
- **Net**: ${total_income - total_expenses:,.2f}

## Flagged Transactions (> $500)
"""
        if flagged:
            summary += "| Date | Description | Amount |\n|------|-------------|--------|\n"
            for txn in flagged:
                summary += f"| {txn.get('date', 'N/A')} | {txn.get('description', 'N/A')} | ${float(txn.get('amount', 0)):,.2f} |\n"
        else:
            summary += "*No flagged transactions*\n"

        summary += "\n## Detected Subscriptions\n"
        if subscriptions:
            summary += "| Service | Amount | Date |\n|---------|--------|------|\n"
            for sub in subscriptions:
                summary += f"| {sub['name']} | ${sub['amount']:,.2f} | {sub['date']} |\n"
        else:
            summary += "*No subscriptions detected*\n"

        # Write summary
        summary_path = self.accounting_dir / f"Import_{date_str}_{filepath.stem}.md"
        summary_path.write_text(summary, encoding="utf-8")

        # If there are flagged items, also create a Needs_Action file
        if flagged:
            action_content = f"""---
type: finance_alert
source: {filepath.name}
received: {timestamp}
priority: high
status: pending
flagged_count: {len(flagged)}
---

## Financial Alert — {len(flagged)} Flagged Transaction(s)

Review required for transactions over $500 threshold.

See full report: Accounting/Import_{date_str}_{filepath.stem}.md

## Flagged Items
"""
            for txn in flagged:
                action_content += f"- **${float(txn.get('amount', 0)):,.2f}** — {txn.get('description', 'N/A')} ({txn.get('date', 'N/A')})\n"

            action_content += "\n## Suggested Actions\n- [ ] Review each flagged transaction\n- [ ] Approve or dispute as needed\n"

            action_path = self.needs_action / f"FINANCE_ALERT_{date_str}.md"
            action_path.write_text(action_content, encoding="utf-8")

        self.log_action("transaction_import", filepath.name, "success", {
            "count": len(transactions),
            "income": total_income,
            "expenses": total_expenses,
            "flagged": len(flagged),
        })
        self.logger.info(f"Processed {len(transactions)} transactions, {len(flagged)} flagged")

    def _parse_csv(self, filepath: Path) -> list[dict]:
        """Parse a CSV transaction file. Handles common bank export formats."""
        transactions = []
        try:
            with open(filepath, newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Normalize field names (banks use different headers)
                    txn = {}
                    for key, value in row.items():
                        key_lower = key.lower().strip()
                        if "date" in key_lower:
                            txn["date"] = value.strip()
                        elif "amount" in key_lower or "debit" in key_lower or "credit" in key_lower:
                            try:
                                txn["amount"] = float(value.strip().replace(",", "").replace("$", ""))
                            except ValueError:
                                pass
                        elif "desc" in key_lower or "memo" in key_lower or "narration" in key_lower:
                            txn["description"] = value.strip()
                        elif "balance" in key_lower:
                            txn["balance"] = value.strip()
                    if txn.get("amount") is not None:
                        transactions.append(txn)
        except Exception as e:
            self.logger.error(f"Error parsing CSV {filepath}: {e}")
        return transactions

    def _parse_json(self, filepath: Path) -> list[dict]:
        """Parse a JSON transaction file."""
        try:
            data = json.loads(filepath.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
            if isinstance(data, dict) and "transactions" in data:
                return data["transactions"]
        except Exception as e:
            self.logger.error(f"Error parsing JSON {filepath}: {e}")
        return []

    def run(self):
        """Run the watchdog observer for transaction files."""
        self.logger.info(f"Watching for transaction files in: {self.watch_dir}")
        handler = TransactionFileHandler(self)
        observer = Observer()
        observer.schedule(handler, str(self.watch_dir), recursive=False)
        observer.start()
        try:
            import time
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Finance watcher stopped by user")
        finally:
            observer.stop()
            observer.join()


def main():
    parser = argparse.ArgumentParser(description="Finance Watcher for AI Employee")
    parser.add_argument("--vault-path", required=True, help="Path to the Obsidian vault")
    parser.add_argument("--watch-dir", default=None, help="Directory to watch for transaction files")
    args = parser.parse_args()

    watcher = FinanceWatcher(args.vault_path, args.watch_dir)
    watcher.run()


if __name__ == "__main__":
    main()
