"""Gmail Watcher — monitors Gmail for unread important emails.

Polls Gmail API for unread important messages and creates .md action files
in vault/Needs_Action/ for Claude to process.

Prerequisites:
    1. Create a Google Cloud project at console.cloud.google.com
    2. Enable the Gmail API
    3. Create OAuth 2.0 credentials (Desktop app)
    4. Download credentials.json to the project root
    5. First run will open browser for OAuth consent

Usage:
    python gmail_watcher.py --vault-path /path/to/vault --credentials /path/to/credentials.json
"""

import argparse
import base64
import logging
from pathlib import Path
from datetime import datetime, timezone

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from base_watcher import BaseWatcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


class GmailWatcher(BaseWatcher):
    """Watches Gmail for unread important emails."""

    def __init__(self, vault_path: str, credentials_path: str, token_path: str | None = None):
        super().__init__(vault_path, check_interval=120)  # Check every 2 minutes
        self.credentials_path = Path(credentials_path)
        self.token_path = Path(token_path) if token_path else self.credentials_path.parent / "token.json"
        self.processed_ids: set[str] = set()
        self.service = self._authenticate()

    def _authenticate(self):
        """Authenticate with Gmail API using OAuth2."""
        creds = None

        if self.token_path.exists():
            creds = Credentials.from_authorized_user_file(str(self.token_path), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(str(self.credentials_path), SCOPES)
                creds = flow.run_local_server(port=0)
            # Save token for future runs
            self.token_path.write_text(creds.to_json(), encoding="utf-8")
            self.logger.info("Gmail authenticated successfully")

        return build("gmail", "v1", credentials=creds)

    def check_for_updates(self) -> list:
        """Fetch unread important emails from Gmail."""
        try:
            results = self.service.users().messages().list(
                userId="me",
                q="is:unread is:important",
                maxResults=10,
            ).execute()
        except Exception as e:
            self.logger.error(f"Gmail API error: {e}")
            return []

        messages = results.get("messages", [])
        new_messages = [m for m in messages if m["id"] not in self.processed_ids]
        return new_messages

    def create_action_file(self, item) -> Path:
        """Fetch full message and create .md action file."""
        msg_id = item["id"]

        try:
            msg = self.service.users().messages().get(
                userId="me", id=msg_id, format="full"
            ).execute()
        except Exception as e:
            self.logger.error(f"Failed to fetch message {msg_id}: {e}")
            return self.needs_action / f"EMAIL_{msg_id}_error.md"

        # Extract headers
        headers = {}
        for h in msg.get("payload", {}).get("headers", []):
            headers[h["name"]] = h["value"]

        sender = headers.get("From", "Unknown")
        subject = headers.get("Subject", "No Subject")
        date = headers.get("Date", "Unknown")
        snippet = msg.get("snippet", "")

        # Try to extract body text
        body = self._extract_body(msg.get("payload", {}))

        # Determine priority based on Company_Handbook keywords
        priority = self._classify_priority(subject, snippet)

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        safe_subject = "".join(c if c.isalnum() or c in " -_" else "" for c in subject)[:50].strip().replace(" ", "_")

        content = f"""---
type: email
from: {sender}
subject: {subject}
date: {date}
received: {timestamp}
gmail_id: {msg_id}
priority: {priority}
status: pending
---

## Email from {sender}

**Subject**: {subject}
**Date**: {date}

### Content
{body or snippet}

## Suggested Actions
- [ ] Reply to sender
- [ ] Forward to relevant party
- [ ] Archive after processing
"""
        filepath = self.needs_action / f"EMAIL_{safe_subject}_{msg_id[:8]}.md"
        filepath.write_text(content, encoding="utf-8")
        self.processed_ids.add(msg_id)
        self.log_action("email_detected", sender, "success", {"subject": subject, "priority": priority})
        return filepath

    def _extract_body(self, payload: dict) -> str:
        """Extract plain text body from Gmail message payload."""
        if payload.get("mimeType") == "text/plain" and payload.get("body", {}).get("data"):
            return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")

        for part in payload.get("parts", []):
            if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
                return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")
            # Check nested parts
            if part.get("parts"):
                result = self._extract_body(part)
                if result:
                    return result
        return ""

    def _classify_priority(self, subject: str, snippet: str) -> str:
        """Classify email priority based on keywords from Company_Handbook."""
        text = f"{subject} {snippet}".lower()
        urgent_keywords = ["urgent", "asap", "emergency", "deadline today", "critical"]
        high_keywords = ["invoice", "payment", "client", "meeting", "contract", "proposal"]

        if any(kw in text for kw in urgent_keywords):
            return "urgent"
        if any(kw in text for kw in high_keywords):
            return "high"
        return "normal"


def main():
    parser = argparse.ArgumentParser(description="Gmail Watcher for AI Employee")
    parser.add_argument("--vault-path", required=True, help="Path to the Obsidian vault")
    parser.add_argument("--credentials", required=True, help="Path to Google OAuth credentials.json")
    parser.add_argument("--token", default=None, help="Path to store/load OAuth token (default: same dir as credentials)")
    parser.add_argument("--interval", type=int, default=120, help="Check interval in seconds (default: 120)")
    args = parser.parse_args()

    watcher = GmailWatcher(args.vault_path, args.credentials, args.token)
    watcher.check_interval = args.interval
    watcher.run()


if __name__ == "__main__":
    main()
