Start an autonomous Ralph Wiggum loop to complete a multi-step task.

## Instructions

The Ralph Wiggum pattern keeps Claude working until a task is fully complete, rather than stopping after one step.

1. Parse the task from: $ARGUMENTS
2. Create a task state file in `vault/In_Progress/` with this format:

```markdown
---
created: [timestamp]
task: [task description]
status: in_progress
iteration: 0
max_iterations: 10
completion_strategy: promise
---

## Task
[Full task description]

## Progress
- [ ] [Step 1]
- [ ] [Step 2]
...

## Log
- [timestamp] Started task
```

3. Begin working on the task immediately:
   - Read relevant vault files for context
   - Execute each step, checking off as you go
   - Update the progress log after each step
   - If a step requires approval, create the approval file and note it

4. After each step, evaluate:
   - Are all steps complete? If yes, move task file to `vault/Done/` and output `TASK_COMPLETE`
   - Are there more steps? Continue working
   - Is a step blocked (waiting for approval)? Note it and output `TASK_COMPLETE` (will resume when approved)

5. When fully complete:
   - Move the task file from `vault/In_Progress/` to `vault/Done/`
   - Update `vault/Dashboard.md`
   - Output: `TASK_COMPLETE`

## Important
- Always update the iteration count in the task file
- If max_iterations is reached, save state and exit gracefully
- Never loop infinitely — always have an exit condition
- Log every action taken in the Progress section

## Output
Report task status: what was completed, what remains, and whether the task is done.
