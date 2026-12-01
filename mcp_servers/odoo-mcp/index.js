/**
 * Odoo MCP Server — ERP integration for the AI Employee.
 *
 * Exposes draft-only accounting tools via Odoo's JSON-RPC API.
 * All write operations create drafts — human approval required to post.
 *
 * Tools: list_invoices, create_draft_invoice, get_invoice, list_partners,
 *        get_account_balance, list_journal_entries
 *
 * Setup:
 *   1. Start Odoo via docker-compose
 *   2. Set ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD env vars
 *   3. Run: node index.js
 */

import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

const ODOO_URL = process.env.ODOO_URL || "http://localhost:8069";
const ODOO_DB = process.env.ODOO_DB || "ai_employee";
const ODOO_USER = process.env.ODOO_USER || "admin";
const ODOO_PASSWORD = process.env.ODOO_PASSWORD || "admin";

let uid = null;

// --- JSON-RPC Helpers ---

async function jsonRpc(url, method, params) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      jsonrpc: "2.0",
      method: method,
      params: params,
      id: Date.now(),
    }),
  });
  const data = await response.json();
  if (data.error) {
    throw new Error(data.error.data?.message || data.error.message || JSON.stringify(data.error));
  }
  return data.result;
}

async function authenticate() {
  if (uid) return uid;
  uid = await jsonRpc(`${ODOO_URL}/jsonrpc`, "call", {
    service: "common",
    method: "authenticate",
    args: [ODOO_DB, ODOO_USER, ODOO_PASSWORD, {}],
  });
  if (!uid) throw new Error("Odoo authentication failed. Check credentials.");
  return uid;
}

async function execute(model, method, args = [], kwargs = {}) {
  const userId = await authenticate();
  return jsonRpc(`${ODOO_URL}/jsonrpc`, "call", {
    service: "object",
    method: "execute_kw",
    args: [ODOO_DB, userId, ODOO_PASSWORD, model, method, args, kwargs],
  });
}

// --- MCP Server ---

const server = new McpServer({
  name: "odoo-mcp",
  version: "0.1.0",
});

// Tool: list_invoices
server.tool(
  "list_invoices",
  "List invoices from Odoo. Optionally filter by state (draft, posted, cancel).",
  {
    state: z.enum(["draft", "posted", "cancel", "all"]).optional().default("all")
      .describe("Invoice state filter"),
    limit: z.number().optional().default(20).describe("Max results"),
  },
  async ({ state, limit }) => {
    const domain = state === "all" ? [] : [["state", "=", state]];
    const invoices = await execute("account.move", "search_read", [domain], {
      fields: ["name", "partner_id", "amount_total", "state", "invoice_date", "move_type"],
      limit,
      order: "create_date desc",
    });

    const formatted = invoices
      .map((inv) =>
        `- **${inv.name}** | ${inv.partner_id?.[1] || "No Partner"} | $${inv.amount_total} | ${inv.state} | ${inv.invoice_date || "No date"}`
      )
      .join("\n");

    return {
      content: [{ type: "text", text: `Invoices (${invoices.length}):\n\n${formatted || "No invoices found."}` }],
    };
  }
);

// Tool: create_draft_invoice
server.tool(
  "create_draft_invoice",
  "Create a DRAFT invoice in Odoo. Does NOT post it — requires human approval to post.",
  {
    partner_name: z.string().describe("Customer/partner name"),
    lines: z.array(z.object({
      description: z.string().describe("Line item description"),
      quantity: z.number().describe("Quantity"),
      price_unit: z.number().describe("Price per unit"),
    })).describe("Invoice line items"),
    invoice_date: z.string().optional().describe("Invoice date (YYYY-MM-DD)"),
  },
  async ({ partner_name, lines, invoice_date }) => {
    // Find or create partner
    let partners = await execute("res.partner", "search_read",
      [[["name", "ilike", partner_name]]],
      { fields: ["id", "name"], limit: 1 }
    );

    let partnerId;
    if (partners.length > 0) {
      partnerId = partners[0].id;
    } else {
      partnerId = await execute("res.partner", "create", [{ name: partner_name }]);
    }

    // Create invoice lines
    const invoiceLines = lines.map((line) => [
      0, 0, {
        name: line.description,
        quantity: line.quantity,
        price_unit: line.price_unit,
      },
    ]);

    // Create draft invoice
    const invoiceData = {
      move_type: "out_invoice",
      partner_id: partnerId,
      invoice_line_ids: invoiceLines,
      state: "draft", // Always draft — never auto-post
    };
    if (invoice_date) invoiceData.invoice_date = invoice_date;

    const invoiceId = await execute("account.move", "create", [invoiceData]);

    // Read back the created invoice
    const invoice = await execute("account.move", "read", [[invoiceId]], {
      fields: ["name", "amount_total", "state"],
    });

    return {
      content: [{
        type: "text",
        text: `Draft invoice created successfully!\n\n` +
          `  Invoice: ${invoice[0].name}\n` +
          `  Partner: ${partner_name}\n` +
          `  Total: $${invoice[0].amount_total}\n` +
          `  State: ${invoice[0].state} (DRAFT — requires approval to post)\n\n` +
          `To post this invoice, approve it in Odoo or move the approval file to vault/Approved/.`,
      }],
    };
  }
);

// Tool: get_invoice
server.tool(
  "get_invoice",
  "Get details of a specific invoice by ID or number.",
  {
    invoice_id: z.number().optional().describe("Invoice ID"),
    invoice_number: z.string().optional().describe("Invoice number (e.g. INV/2026/0001)"),
  },
  async ({ invoice_id, invoice_number }) => {
    let domain;
    if (invoice_id) {
      domain = [["id", "=", invoice_id]];
    } else if (invoice_number) {
      domain = [["name", "=", invoice_number]];
    } else {
      return { content: [{ type: "text", text: "Provide either invoice_id or invoice_number." }] };
    }

    const invoices = await execute("account.move", "search_read", [domain], {
      fields: ["name", "partner_id", "amount_total", "amount_residual", "state",
               "invoice_date", "invoice_date_due", "invoice_line_ids", "move_type"],
      limit: 1,
    });

    if (invoices.length === 0) {
      return { content: [{ type: "text", text: "Invoice not found." }] };
    }

    const inv = invoices[0];

    // Get line items
    const lines = await execute("account.move.line", "read", [inv.invoice_line_ids], {
      fields: ["name", "quantity", "price_unit", "price_subtotal"],
    });

    const lineItems = lines
      .filter((l) => l.name && l.price_unit > 0)
      .map((l) => `  - ${l.name}: ${l.quantity} x $${l.price_unit} = $${l.price_subtotal}`)
      .join("\n");

    return {
      content: [{
        type: "text",
        text: `Invoice: ${inv.name}\n` +
          `Partner: ${inv.partner_id?.[1]}\n` +
          `Date: ${inv.invoice_date || "N/A"}\n` +
          `Due: ${inv.invoice_date_due || "N/A"}\n` +
          `Total: $${inv.amount_total}\n` +
          `Remaining: $${inv.amount_residual}\n` +
          `State: ${inv.state}\n\n` +
          `Line Items:\n${lineItems || "  No line items"}`,
      }],
    };
  }
);

// Tool: list_partners
server.tool(
  "list_partners",
  "List customers/partners from Odoo.",
  {
    search: z.string().optional().describe("Search by name"),
    limit: z.number().optional().default(20).describe("Max results"),
  },
  async ({ search, limit }) => {
    const domain = search ? [["name", "ilike", search]] : [];
    const partners = await execute("res.partner", "search_read", [domain], {
      fields: ["name", "email", "phone", "total_invoiced"],
      limit,
    });

    const formatted = partners
      .map((p) => `- **${p.name}** | ${p.email || "no email"} | Invoiced: $${p.total_invoiced || 0}`)
      .join("\n");

    return {
      content: [{ type: "text", text: `Partners (${partners.length}):\n\n${formatted || "No partners found."}` }],
    };
  }
);

// Tool: get_account_balance
server.tool(
  "get_account_balance",
  "Get account balances summary from Odoo.",
  {},
  async () => {
    const accounts = await execute("account.account", "search_read", [[]], {
      fields: ["name", "code", "account_type", "current_balance"],
      order: "code",
    });

    const formatted = accounts
      .filter((a) => a.current_balance !== 0)
      .map((a) => `- ${a.code} ${a.name}: $${a.current_balance?.toFixed(2) || "0.00"}`)
      .join("\n");

    return {
      content: [{ type: "text", text: `Account Balances:\n\n${formatted || "No accounts with balances."}` }],
    };
  }
);

// --- Start ---

async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch(console.error);
