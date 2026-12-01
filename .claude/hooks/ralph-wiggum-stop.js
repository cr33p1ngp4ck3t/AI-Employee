#!/usr/bin/env node

/**
 * Ralph Wiggum Stop Hook
 *
 * This hook intercepts Claude Code's stop/exit and checks if the current task
 * is actually complete. If not, it blocks the exit and re-injects the prompt
 * so Claude keeps working.
 *
 * Completion strategies:
 * 1. Promise-based: Claude outputs <promise>TASK_COMPLETE</promise>
 * 2. File-based: Task file has been moved to vault/Done/
 *
 * Usage in .claude/settings.json hooks config:
 *   "hooks": {
 *     "stop": [{ "command": "node .claude/hooks/ralph-wiggum-stop.js" }]
 *   }
 *
 * Environment:
 *   RALPH_TASK_FILE — path to the task state file (created by /ralph-loop skill)
 *   RALPH_MAX_ITERATIONS — max loops before forced exit (default: 10)
 */

import { readFileSync, existsSync } from "fs";
import { resolve } from "path";

const VAULT_DONE = resolve(process.env.VAULT_PATH || "vault", "Done");
const MAX_ITERATIONS = parseInt(process.env.RALPH_MAX_ITERATIONS || "10", 10);

// Read the hook input from stdin
let input = "";
process.stdin.setEncoding("utf-8");
process.stdin.on("data", (chunk) => (input += chunk));
process.stdin.on("end", () => {
  try {
    const hookData = JSON.parse(input);
    const transcript = hookData.transcript_summary || hookData.output || "";

    // Strategy 1: Check for promise-based completion
    if (transcript.includes("TASK_COMPLETE")) {
      // Task is done — allow exit
      process.stdout.write(JSON.stringify({ decision: "allow" }));
      process.exit(0);
    }

    // Strategy 2: Check if task file was moved to Done/
    const taskFile = process.env.RALPH_TASK_FILE;
    if (taskFile) {
      const taskName = taskFile.split(/[/\\]/).pop();
      const doneFile = resolve(VAULT_DONE, taskName);
      if (existsSync(doneFile)) {
        process.stdout.write(JSON.stringify({ decision: "allow" }));
        process.exit(0);
      }
    }

    // Check iteration count
    const iteration = parseInt(process.env.RALPH_ITERATION || "0", 10);
    if (iteration >= MAX_ITERATIONS) {
      console.error(
        `Ralph Wiggum: Max iterations (${MAX_ITERATIONS}) reached. Allowing exit.`
      );
      process.stdout.write(JSON.stringify({ decision: "allow" }));
      process.exit(0);
    }

    // Task not complete — block exit and continue
    process.stdout.write(
      JSON.stringify({
        decision: "block",
        reason:
          "Task not yet complete. Continue working. Check vault/Done/ or output TASK_COMPLETE when finished.",
      })
    );
    process.exit(0);
  } catch (e) {
    // On error, allow exit to avoid getting stuck
    console.error(`Ralph Wiggum hook error: ${e.message}`);
    process.stdout.write(JSON.stringify({ decision: "allow" }));
    process.exit(0);
  }
});
