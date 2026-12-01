Process all items in the AI Employee's inbox and create action plans.

## Instructions

1. Read all `.md` files in `vault/Needs_Action/` directory
2. For each item, read its frontmatter to determine the type (email, file_drop, whatsapp, etc.) and priority
3. Read `vault/Company_Handbook.md` to understand the rules and permission boundaries
4. For each item, decide the appropriate action:

### Decision Logic
- **Auto-approvable actions** (per Company_Handbook): Execute directly and log
- **Requires approval**: Create an approval request file in `vault/Pending_Approval/`
- **Needs more context**: Add notes to the item and keep in Needs_Action

5. For each item that needs a multi-step plan, create a Plan file in `vault/Plans/` with this format:

```markdown
---
created: [timestamp]
source: [original file path]
status: pending
---

## Objective
[What needs to be done]

## Steps
- [ ] Step 1
- [ ] Step 2
- [ ] Step 3 (REQUIRES APPROVAL)

## Notes
[Any context or decisions made]
```

6. After processing each item:
   - If fully handled: move the original file to `vault/Done/`
   - If plan created: update the item's status to `in_progress`
   - If approval needed: create file in `vault/Pending_Approval/`

7. Update `vault/Dashboard.md` with:
   - Count of items processed
   - Any pending approvals created
   - Summary of actions taken

## Priority Order
Process items in this order: urgent > high > normal > low

## Output
After processing, provide a brief summary of:
- How many items were processed
- Actions taken for each
- Any items requiring human attention
