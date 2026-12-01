/**
 * Email MCP Server — Gmail integration for the AI Employee.
 *
 * Exposes tools: send_email, draft_email, search_email, list_labels
 * Uses Gmail API with OAuth2 credentials.
 *
 * Setup:
 *   1. Set GMAIL_CREDENTIALS_PATH and GMAIL_TOKEN_PATH env vars
 *   2. Run: node index.js
 *   3. Add to Claude Code MCP config
 */

import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { google } from "googleapis";
import { readFileSync, writeFileSync, existsSync } from "fs";
import { z } from "zod";

const SCOPES = [
  "https://www.googleapis.com/auth/gmail.send",
  "https://www.googleapis.com/auth/gmail.compose",
  "https://www.googleapis.com/auth/gmail.readonly",
];

// --- Auth ---

function getCredentialsPath() {
  return process.env.GMAIL_CREDENTIALS_PATH || "./credentials.json";
}

function getTokenPath() {
  return process.env.GMAIL_TOKEN_PATH || "./token.json";
}

async function getAuthClient() {
  const credPath = getCredentialsPath();
  if (!existsSync(credPath)) {
    throw new Error(
      `Credentials file not found at ${credPath}. Set GMAIL_CREDENTIALS_PATH env var.`
    );
  }

  const credentials = JSON.parse(readFileSync(credPath, "utf-8"));
  const { client_id, client_secret, redirect_uris } =
    credentials.installed || credentials.web;

  const oAuth2Client = new google.auth.OAuth2(
    client_id,
    client_secret,
    redirect_uris?.[0] || "http://localhost"
  );

  const tokenPath = getTokenPath();
  if (existsSync(tokenPath)) {
    const token = JSON.parse(readFileSync(tokenPath, "utf-8"));
    oAuth2Client.setCredentials(token);

    // Auto-refresh if expired
    if (token.expiry_date && Date.now() >= token.expiry_date) {
      const { credentials: newCreds } = await oAuth2Client.refreshAccessToken();
      oAuth2Client.setCredentials(newCreds);
      writeFileSync(tokenPath, JSON.stringify(newCreds), "utf-8");
    }
  } else {
    throw new Error(
      `Token file not found at ${tokenPath}. Run the Gmail watcher first to authenticate.`
    );
  }

  return oAuth2Client;
}

async function getGmail() {
  const auth = await getAuthClient();
  return google.gmail({ version: "v1", auth });
}

// --- Helpers ---

function encodeEmail({ to, subject, body, cc, bcc }) {
  const lines = [
    `To: ${to}`,
    cc ? `Cc: ${cc}` : null,
    bcc ? `Bcc: ${bcc}` : null,
    `Subject: ${subject}`,
    "Content-Type: text/plain; charset=utf-8",
    "",
    body,
  ].filter(Boolean);

  const raw = lines.join("\r\n");
  return Buffer.from(raw)
    .toString("base64")
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");
}

// --- MCP Server ---

const server = new McpServer({
  name: "email-mcp",
  version: "0.1.0",
});

// Tool: send_email
server.tool(
  "send_email",
  "Send an email via Gmail. Use this for approved outgoing emails.",
  {
    to: z.string().describe("Recipient email address"),
    subject: z.string().describe("Email subject line"),
    body: z.string().describe("Email body (plain text)"),
    cc: z.string().optional().describe("CC recipients (comma-separated)"),
    bcc: z.string().optional().describe("BCC recipients (comma-separated)"),
  },
  async ({ to, subject, body, cc, bcc }) => {
    const dryRun = process.env.DRY_RUN === "true";

    if (dryRun) {
      return {
        content: [
          {
            type: "text",
            text: `[DRY RUN] Would send email:\n  To: ${to}\n  Subject: ${subject}\n  Body: ${body.substring(0, 100)}...`,
          },
        ],
      };
    }

    const gmail = await getGmail();
    const raw = encodeEmail({ to, subject, body, cc, bcc });

    const result = await gmail.users.messages.send({
      userId: "me",
      requestBody: { raw },
    });

    return {
      content: [
        {
          type: "text",
          text: `Email sent successfully.\n  To: ${to}\n  Subject: ${subject}\n  Message ID: ${result.data.id}`,
        },
      ],
    };
  }
);

// Tool: draft_email
server.tool(
  "draft_email",
  "Create a draft email in Gmail (does NOT send). Use for emails awaiting approval.",
  {
    to: z.string().describe("Recipient email address"),
    subject: z.string().describe("Email subject line"),
    body: z.string().describe("Email body (plain text)"),
    cc: z.string().optional().describe("CC recipients"),
  },
  async ({ to, subject, body, cc }) => {
    const gmail = await getGmail();
    const raw = encodeEmail({ to, subject, body, cc });

    const result = await gmail.users.drafts.create({
      userId: "me",
      requestBody: {
        message: { raw },
      },
    });

    return {
      content: [
        {
          type: "text",
          text: `Draft created successfully.\n  To: ${to}\n  Subject: ${subject}\n  Draft ID: ${result.data.id}`,
        },
      ],
    };
  }
);

// Tool: search_email
server.tool(
  "search_email",
  "Search Gmail for emails matching a query. Uses Gmail search syntax.",
  {
    query: z
      .string()
      .describe(
        'Gmail search query (e.g. "from:client@email.com", "subject:invoice", "is:unread")'
      ),
    max_results: z
      .number()
      .optional()
      .default(10)
      .describe("Max number of results to return"),
  },
  async ({ query, max_results }) => {
    const gmail = await getGmail();

    const list = await gmail.users.messages.list({
      userId: "me",
      q: query,
      maxResults: max_results,
    });

    const messages = list.data.messages || [];
    if (messages.length === 0) {
      return {
        content: [{ type: "text", text: "No emails found matching the query." }],
      };
    }

    // Fetch details for each message
    const details = await Promise.all(
      messages.map(async (m) => {
        const msg = await gmail.users.messages.get({
          userId: "me",
          id: m.id,
          format: "metadata",
          metadataHeaders: ["From", "Subject", "Date"],
        });
        const headers = {};
        for (const h of msg.data.payload?.headers || []) {
          headers[h.name] = h.value;
        }
        return {
          id: m.id,
          from: headers.From || "Unknown",
          subject: headers.Subject || "No Subject",
          date: headers.Date || "Unknown",
          snippet: msg.data.snippet || "",
        };
      })
    );

    const formatted = details
      .map(
        (d) =>
          `- **${d.subject}**\n  From: ${d.from}\n  Date: ${d.date}\n  ${d.snippet}`
      )
      .join("\n\n");

    return {
      content: [
        {
          type: "text",
          text: `Found ${details.length} email(s):\n\n${formatted}`,
        },
      ],
    };
  }
);

// Tool: list_labels
server.tool(
  "list_labels",
  "List all Gmail labels/folders.",
  {},
  async () => {
    const gmail = await getGmail();
    const res = await gmail.users.labels.list({ userId: "me" });
    const labels = (res.data.labels || [])
      .map((l) => `- ${l.name} (${l.type})`)
      .join("\n");

    return {
      content: [{ type: "text", text: `Gmail Labels:\n${labels}` }],
    };
  }
);

// --- Start ---

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch(console.error);
