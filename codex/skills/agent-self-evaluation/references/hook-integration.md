# Automating the Session-End Reminder

This reference describes an optional way to automatically remind the agent to self-evaluate at the end of a session. The exact mechanism depends on what your harness supports:

- **Claude Code** has a native hook system (`hooks/hooks.json`) with lifecycle events like `Stop` and `PostToolUse`. See the example below.
- **Other harnesses/CLIs** (Codex, custom agent loops, CI wrappers, etc.) may not have an equivalent hook system. If yours doesn't, skip automation and rely on manual invocation (see below) — the skill's "When to Activate" section already covers the trigger conditions.

## Claude Code Example

Add this hook to `hooks/hooks.json` to remind the agent to self-evaluate at the end of every session (the hook echoes a reminder; it does not run the evaluator automatically):

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "echo '[Self-Eval] Session complete. Consider running agent-self-evaluation to rate your output.'"
          }
        ],
        "description": "Remind agent to self-evaluate at session end"
      }
    ]
  }
}
```

`Stop` events do not require a `matcher` field (it is optional for `Stop`, `Notification`, `UserPromptSubmit`, and `SubagentStop` per `scripts/ci/validate-hooks.js`). If omitted, the hook object only needs `hooks` and metadata such as `description`.

## Integration with the Python Evaluator

The `scripts/evaluate.py` script can be used as a standalone tool, independent of any hook system:

```bash
# Pipe agent output directly
echo "Your agent response here" | python3 skills/agent-self-evaluation/scripts/evaluate.py

# From files
python3 skills/agent-self-evaluation/scripts/evaluate.py --task task.txt --output response.txt
```

To integrate it into a hook (Claude Code) or an equivalent automation step in another harness, capture the last agent output to a file first, then run the evaluator. For lightweight reminders after shell-based verification (Claude Code example), use a simple supported matcher string:

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "echo '[Self-Eval] If this command completed verification for a non-trivial task, consider running agent-self-evaluation.'"
          }
        ],
        "description": "Remind agent to self-evaluate after shell verification"
      }
    ]
  }
}
```

This avoids documenting unsupported command-expression matcher syntax. If your harness supports command-level matcher expressions, prefer a word-boundary regex such as `\b(pytest|npm test|go test)\b` rather than a broad `test` substring.

These hooks are opt-in. Add them to your local `hooks/hooks.json` if you want automated evaluation prompts, and only if your harness actually supports this hook system.

## Manual Usage (Recommended)

The most reliable approach — and the only one that works across every harness — is manual invocation: the agent runs self-evaluation as part of its workflow when the `agent-self-evaluation` skill is active, without requiring any hook configuration. The skill's "When to Activate" section already covers trigger conditions (multi-file changes, debugging sessions, design documents).
