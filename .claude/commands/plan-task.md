Create a structured plan for a task in the AI Employee vault.

## Instructions

1. Read `vault/Company_Handbook.md` to understand rules and boundaries
2. Read `vault/Business_Goals.md` for context on current objectives
3. Analyze the task: $ARGUMENTS
4. Break the task into concrete, actionable steps
5. Identify which steps require human approval (per Company_Handbook rules)
6. Create a Plan file in `vault/Plans/` with this format:

```markdown
---
created: [current timestamp]
task: [brief task description]
status: pending
estimated_steps: [number]
requires_approval: [yes/no]
---

## Objective
[Clear statement of what this plan achieves]

## Context
[Relevant background from Business_Goals or other vault files]

## Steps
- [ ] Step 1: [description]
- [ ] Step 2: [description]
- [ ] Step 3: [description] (REQUIRES APPROVAL)

## Approval Required
[List any steps that need human approval and why]

## Success Criteria
[How to know the task is complete]

## Risks & Notes
[Any concerns, edge cases, or dependencies]
```

7. If the task relates to an existing item in `vault/Needs_Action/`, link them
8. Update `vault/Dashboard.md` to reflect the new plan

## Output
Confirm the plan was created and summarize the key steps.
