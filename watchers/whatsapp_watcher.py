"""WhatsApp Watcher — monitors WhatsApp Web for unread messages.

Uses Playwright to automate WhatsApp Web, checking for unread messages
that contain priority keywords. Creates .md action files in vault/Needs_Action/.

Prerequisites:
    1. Install playwright: pip install playwright
    2. Install browsers: playwright install chromium
    3. First run will show QR code — scan with your phone to link

Usage:
    python whatsapp_watcher.py --vault-path /path/to/vault
    python whatsapp_watcher.py --vault-path /path/to/vault --session ./whatsapp_session
"""

import argparse
import logging
import re
import time
from pathlib import Path
from datetime import datetime, timezone

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

from base_watcher import BaseWatcher

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)


class WhatsAppWatcher(BaseWatcher):
    """Watches WhatsApp Web for unread messages with priority keywords."""

    # Priority keywords — messages with these get flagged as urgent/high
    PRIORITY_KEYWORDS = ["urgent", "asap", "invoice", "payment", "help", "deadline", "emergency", "client"]
    # Catch ALL unread messages, not just keyword matches
    CATCH_ALL = True

    def __init__(self, vault_path: str, session_path: str | None = None):
        super().__init__(vault_path, check_interval=30)
        self.session_path = Path(session_path) if session_path else Path("./whatsapp_session")
        self.session_path.mkdir(parents=True, exist_ok=True)
        self.processed_chats: set[str] = set()
        self._playwright = None
        self._browser = None
        self._page = None

    def _ensure_browser(self):
        """Launch browser with persistent context (keeps WhatsApp session)."""
        if self._page and not self._page.is_closed():
            return

        self.logger.info("Launching WhatsApp Web browser...")
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch_persistent_context(
            str(self.session_path),
            headless=False,  # Must be visible for QR code scan on first run
            args=["--disable-blink-features=AutomationControlled"],
        )
        self._page = self._browser.pages[0] if self._browser.pages else self._browser.new_page()
        self._page.goto("https://web.whatsapp.com")

        # Wait for WhatsApp to load (either QR code or chat list)
        self.logger.info("Waiting for WhatsApp Web to load (scan QR code if needed)...")
        try:
            self._page.wait_for_selector(
                'div[aria-label="Chat list"], div[data-testid="chat-list"], canvas[aria-label="Scan this QR code to link a device!"]',
                timeout=120000,
            )
            # If QR code is showing, wait for actual login
            if self._page.query_selector('canvas[aria-label="Scan this QR code to link a device!"]'):
                self.logger.info("QR code displayed — scan with your phone to continue")
                self._page.wait_for_selector(
                    'div[aria-label="Chat list"], div[data-testid="chat-list"]',
                    timeout=300000,  # 5 min to scan
                )
            self.logger.info("WhatsApp Web loaded successfully")
        except PlaywrightTimeout:
            self.logger.error("Timed out waiting for WhatsApp Web to load")
            raise

    def check_for_updates(self) -> list:
        """Find unread chats — uses JS to extract data directly from the DOM."""
        self._ensure_browser()
        messages = []

        try:
            # Use JavaScript to find unread chats — more resilient than CSS selectors
            unread_chats = self._page.evaluate("""() => {
                const results = [];
                // Find all chat rows in the sidebar
                const chatRows = document.querySelectorAll('[role="listitem"], [data-testid="cell-frame-container"], div[class*="chat"]');

                for (const row of chatRows) {
                    // Look for unread count badge — any small span with a number inside the chat row
                    const badges = row.querySelectorAll('span[data-testid="icon-unread-count"], span[aria-label*="unread"]');

                    // Fallback: find small circular spans with just a number (WhatsApp unread style)
                    let unreadCount = 0;
                    let badgeEl = null;

                    for (const b of badges) {
                        const text = b.textContent.trim();
                        if (/^\\d+$/.test(text)) {
                            unreadCount = parseInt(text);
                            badgeEl = b;
                            break;
                        }
                    }

                    if (!badgeEl) {
                        // Broader search: any span in the row that looks like an unread count
                        const allSpans = row.querySelectorAll('span');
                        for (const s of allSpans) {
                            const text = s.textContent.trim();
                            const rect = s.getBoundingClientRect();
                            // Small element with just a number = likely unread badge
                            if (/^\\d+$/.test(text) && rect.width < 40 && rect.height < 40 && rect.width > 0) {
                                unreadCount = parseInt(text);
                                badgeEl = s;
                                break;
                            }
                        }
                    }

                    if (!badgeEl || unreadCount === 0) continue;

                    // Extract chat name
                    const nameEl = row.querySelector('span[title]');
                    const chatName = nameEl ? nameEl.getAttribute('title') : '';
                    if (!chatName) continue;

                    // Extract preview text
                    const previewEl = row.querySelector('span[data-testid="last-msg-status"]')
                        || row.querySelector('[data-testid="msg-text"]')
                        || row.querySelector('span[class*="message"]');
                    let preview = '';
                    if (previewEl) {
                        preview = previewEl.textContent.trim();
                    } else {
                        // Fallback: get the second span[title] or last text content
                        const spans = row.querySelectorAll('span');
                        for (const s of spans) {
                            const t = s.textContent.trim();
                            if (t.length > 5 && t !== chatName && !/^\\d+$/.test(t)) {
                                preview = t;
                                break;
                            }
                        }
                    }

                    results.push({ chatName, preview, unreadCount: unreadCount.toString() });
                }

                return results;
            }""")

            self.logger.info(f"DOM scan found {len(unread_chats)} unread chats")

            # Debug: dump sidebar structure on first run
            if not hasattr(self, '_debug_done'):
                self._debug_done = True
                try:
                    debug_info = self._page.evaluate("""() => {
                        const side = document.getElementById('pane-side');
                        if (!side) return 'No #pane-side found. Body classes: ' + document.body.className;
                        const items = side.querySelectorAll('[role="listitem"], [data-testid="cell-frame-container"]');
                        if (items.length === 0) {
                            // Try broader: any div with a span[title]
                            const titled = side.querySelectorAll('span[title]');
                            const titles = Array.from(titled).slice(0, 10).map(s => s.getAttribute('title'));
                            return 'No listitem/cell-frame found. span[title] count: ' + titled.length + ', names: ' + JSON.stringify(titles);
                        }
                        return 'Found ' + items.length + ' chat rows. First row classes: ' + items[0].className + ', First row HTML (500 chars): ' + items[0].innerHTML.substring(0, 500);
                    }""")
                    self.logger.info(f"DOM DEBUG: {debug_info}")

                    # Also save screenshot
                    self._page.screenshot(path=str(Path(self.vault_path) / "Logs" / "whatsapp_debug.png"))
                    self.logger.info("Debug screenshot saved")
                except Exception as e:
                    self.logger.error(f"Debug dump failed: {e}")

            for chat in unread_chats:
                chat_name = chat["chatName"]
                preview_text = chat["preview"]
                unread_count = chat["unreadCount"]
                chat_id = f"{chat_name}_{unread_count}"

                if chat_id in self.processed_chats:
                    continue

                # Check for priority keywords
                combined_text = f"{chat_name} {preview_text}".lower()
                matched_keywords = [kw for kw in self.PRIORITY_KEYWORDS if kw in combined_text]

                if self.CATCH_ALL or matched_keywords:
                    messages.append({
                        "chat_name": chat_name,
                        "preview": preview_text,
                        "unread_count": unread_count,
                        "keywords": matched_keywords if matched_keywords else ["none"],
                        "chat_id": chat_id,
                    })
                    self.logger.info(f"Detected: {chat_name} ({unread_count} unread) — \"{preview_text[:50]}\"")

        except Exception as e:
            self.logger.error(f"Error checking WhatsApp: {e}", exc_info=True)
            # Take debug screenshot on error
            try:
                self._page.screenshot(path=str(Path(self.vault_path) / "Logs" / "whatsapp_debug.png"))
                self.logger.info("Debug screenshot saved to vault/Logs/whatsapp_debug.png")
            except Exception:
                pass

        return messages

    def create_action_file(self, item) -> Path:
        """Create .md action file for a WhatsApp message."""
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        safe_name = re.sub(r"[^\w\s-]", "", item["chat_name"])[:30].strip().replace(" ", "_")

        if any(kw in ["urgent", "asap", "emergency"] for kw in item["keywords"]):
            priority = "urgent"
        elif any(kw in ["invoice", "payment", "client", "deadline"] for kw in item["keywords"]):
            priority = "high"
        else:
            priority = "normal"

        content = f"""---
type: whatsapp
from: {item["chat_name"]}
received: {timestamp}
unread_count: {item["unread_count"]}
keywords: {", ".join(item["keywords"])}
priority: {priority}
status: pending
---

## WhatsApp Message from {item["chat_name"]}

**Unread messages**: {item["unread_count"]}
**Preview**: {item["preview"]}
**Triggered by keywords**: {", ".join(item["keywords"])}

## Suggested Actions
- [ ] Open WhatsApp and read full conversation
- [ ] Reply to {item["chat_name"]}
- [ ] Create follow-up task if needed
"""
        filepath = self.needs_action / f"WHATSAPP_{safe_name}_{date_str}.md"
        filepath.write_text(content, encoding="utf-8")
        self.processed_chats.add(item["chat_id"])
        self.log_action("whatsapp_detected", item["chat_name"], "success", {
            "keywords": item["keywords"],
            "unread": item["unread_count"],
        })
        return filepath

    def run(self):
        """Override run to handle browser lifecycle."""
        self.logger.info(f"Starting WhatsApp Watcher (interval: {self.check_interval}s)")
        try:
            while True:
                try:
                    items = self.check_for_updates()
                    for item in items:
                        filepath = self.create_action_file(item)
                        self.logger.info(f"Created action file: {filepath.name}")
                    if items:
                        self.logger.info(f"Processed {len(items)} new WhatsApp messages")
                except KeyboardInterrupt:
                    raise
                except Exception as e:
                    self.logger.error(f"Error in watcher loop: {e}", exc_info=True)
                time.sleep(self.check_interval)
        except KeyboardInterrupt:
            self.logger.info("WhatsApp watcher stopped by user")
        finally:
            if self._browser:
                self._browser.close()
            if self._playwright:
                self._playwright.stop()


def main():
    parser = argparse.ArgumentParser(description="WhatsApp Watcher for AI Employee")
    parser.add_argument("--vault-path", required=True, help="Path to the Obsidian vault")
    parser.add_argument("--session", default=None, help="Path to WhatsApp session storage")
    parser.add_argument("--interval", type=int, default=30, help="Check interval in seconds")
    args = parser.parse_args()

    watcher = WhatsAppWatcher(args.vault_path, args.session)
    watcher.check_interval = args.interval
    watcher.run()


if __name__ == "__main__":
    main()
