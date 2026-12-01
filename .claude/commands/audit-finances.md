Audit financial transactions and generate a financial health report.

## Instructions

1. Read `vault/Business_Goals.md` for revenue targets and metric thresholds
2. Read `vault/Company_Handbook.md` for financial rules (flag amounts, subscription audit rules)
3. Read all files in `vault/Accounting/` for transaction data
4. Analyze transactions for:
   - **Subscriptions**: Identify recurring charges, flag unused ones (no activity 30+ days)
   - **Anomalies**: Duplicate charges, unexpected amounts, new payees
   - **Budget tracking**: Compare spending against category budgets
   - **Revenue**: Track income vs. monthly target

5. Generate an audit report at `vault/Accounting/Audit_[YYYY-MM-DD].md`:

```markdown
---
generated: [timestamp]
period: [month/quarter]
type: financial_audit
---

# Financial Audit Report

## Summary
| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| Revenue MTD | $X | $Y | On Track / Behind |
| Expenses MTD | $X | $Y | Within Budget / Over |
| Net | $X | - | - |

## Subscription Review
| Service | Monthly Cost | Last Used | Recommendation |
|---------|-------------|-----------|----------------|
| [name] | $X | [date] | Keep / Cancel / Review |

## Flagged Transactions
[List any transactions that exceed thresholds or look anomalous]

## Recommendations
[Actionable suggestions for cost optimization]
```

6. If any action is recommended (e.g., cancel subscription), create an approval file in `vault/Pending_Approval/`
7. Update `vault/Dashboard.md` financial summary section

## Output
Summarize the audit findings: total revenue, total expenses, and any flagged items.
