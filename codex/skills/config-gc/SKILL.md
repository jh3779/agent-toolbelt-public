---
name: config-gc
description: Garbage collection for your Claude Code / Codex configuration. Periodically scans ~/.claude and ~/.codex (skills, agents, memory, hooks, permissions, MCP servers, plugins, caches) for redundant, stale, orphaned, or low-value items, then walks the user through a confirm-each-deletion cleanup. Use when the user says "clean up my config", "config GC", "too many skills", "audit my setup", or asks for a periodic config review.
metadata:
  origin: ECC (adapted 2026-08-08 — mirrored from the Claude Code version, no local logs/hooks assumed, tailored to this machine's ~/.claude and ~/.codex layout)
---

# Config GC — Garbage Collection for Claude Code / Codex Setups

Borrowed from runtime garbage collection: periodically scan for objects that are no longer referenced, redundant, expired, or low-value, and reclaim the space. The critical difference: **here, collection requires a human in the loop. Never delete autonomously.**

This skill is a **manual audit workflow**, not an automated one. It does not assume any pre-installed cleanup hook or scheduler — every command below is meant to be run and reviewed by you during the session, with the target directory always confirmed with the user first (default: `~/.codex`, but `~/.claude` or a project's `.claude/` are equally valid targets — see "Applying to ~/.claude" below).

## When to Activate

- The user asks to clean up, audit, or slim down their Claude Code / Codex configuration
- The user complains about too many skills, noisy agents, or slow session startup
- A monthly/periodic config review is due
- After absorbing a large skill pack from another repo, to reconcile overlaps with the existing setup

Do NOT activate for: cleaning project source code (that's refactoring), clearing chat history, or uninstalling Codex/Claude Code itself.

## Design Philosophy

1. **Append-only configs leak.** Skills, memory files, hooks, and permission entries only ever get added. Without periodic review they rot silently.
2. **Regular audits beat one-time purges.** Scan every ~30 days, propose a small batch of candidates each time.
3. **Per-channel strategies.** Each accumulation type (skills, permissions, ...) has its own staleness signals — don't apply one rule everywhere.
4. **Soft-delete first.** Rename to `.disabled` > move to `~/.codex/_gc_trash/` > real deletion. Always keep an undo path.
5. **Forced human-in-the-loop.** Every candidate gets its own `[y/n/skip]` confirmation. No "yes to all" shortcut.
6. **Keep a log.** Every GC run appends to `~/.codex/gc_log.md`: what was touched, why, and how to undo it.

## Scan Channels (~/.codex)

| # | Channel | Path | Staleness / redundancy signals |
|---|---------|------|--------------------------------|
| 1 | Skills | `~/.codex/skills/*/` (each has `SKILL.md` + `agents/openai.yaml`) | Heavily overlapping names/descriptions; never mentioned in recent sessions; broken or empty `SKILL.md`; `agents/openai.yaml` missing while `SKILL.md` exists (or vice versa) |
| 2 | Rules/config | `AGENTS.md`, `~/.codex/config.toml` | Sections that duplicate a skill instead of pointing to it; stale project references |
| 3 | Session/history state | `~/.codex/logs_*.sqlite`, `~/.codex/memories_*.sqlite`, `~/.codex/goals_*.sqlite`, `~/.codex/history.jsonl` | Very large sqlite/log files with no corresponding active project; superseded by newer state |
| 4 | Plugins | `~/.codex/plugins/` | Installed plugins never invoked |
| 5 | Permissions / sandbox config | wherever the CLI stores approval/sandbox settings | Duplicate or overly broad entries |
| 6 | Runtime caches | `~/.codex/cache/`, `~/.codex/.tmp/`, `~/.codex/attachments/`, `~/.codex/generated_images/` | Sort by size and mtime; propose items >30 days old and large |

## Workflow

1. **Confirm the target root** with the user if not already clear from context (default `~/.codex`; could be `~/.claude` or a project's `.claude/`/`AGENTS.md` scope).
2. **Scan** the channels above (or the subset the user names). For each channel, run the relevant read-only commands and collect candidates with: path, channel, signal that flagged it, size, last-modified.
3. **Rank** by confidence (broken/orphaned = high; merely old = low) and present as a numbered table. Cap each run at ~20 candidates — GC is periodic, not exhaustive.
4. **Confirm one by one.** For each candidate show the evidence, then ask `[y/n/skip]`. The user can stop at any point.
5. **Soft-delete confirmed items**: prefer `.disabled` rename for skills and `_gc_trash/<date>/` move for files. Only hard-delete when the user explicitly asks.
6. **Log** the run to `~/.codex/gc_log.md`: timestamp, items actioned, undo instructions.
7. **Report**: reclaimed size, channels still healthy, suggested next review date.

## Example Scan Commands

Skills missing either half of the required pair (channel 1):

```bash
for d in ~/.codex/skills/*/; do
  [[ -f "$d/SKILL.md" ]] || echo "BROKEN (no SKILL.md): $d"
  [[ -f "$d/agents/openai.yaml" ]] || echo "MISSING openai.yaml: $d"
done
```

Largest stale caches (channel 6):

```bash
find ~/.codex/cache ~/.codex/.tmp -type f -mtime +30 \
  -exec du -k {} + 2>/dev/null | sort -rn | head -20
```

Soft-delete with undo path:

```bash
gc_date=$(date +%Y-%m-%d)
mkdir -p ~/.codex/_gc_trash/$gc_date
mv ~/.codex/skills/dead-skill ~/.codex/_gc_trash/$gc_date/
echo "$(date -Iseconds) moved skills/dead-skill -> _gc_trash/$gc_date/ (undo: mv back)" >> ~/.codex/gc_log.md
```

## Applying to ~/.claude

The same workflow (confirm-each-deletion, soft-delete, log) applies to a Claude Code setup, with different paths:

| Channel | Codex path | Claude Code equivalent |
|---|---|---|
| Skills | `~/.codex/skills/*/` | `~/.claude/skills/*/` |
| Config / rules | `AGENTS.md`, `config.toml` | `CLAUDE.md` |
| Custom agents | — | `~/.claude/agents/*.md` |
| Session/project history | sqlite files | `~/.claude/projects/`, `~/.claude/sessions/` |
| Plugins | `~/.codex/plugins/` | `~/.claude/plugins/` |
| Permissions | sandbox/approval config | `permissions.allow`/`deny` in `settings.json`/`settings.local.json` |

Use a separate log (`~/.claude/gc_log.md`) so the two ecosystems don't share one undo trail.

## Anti-Patterns

- **Bulk approval.** Asking "delete all 15? [y/n]" defeats the design. One item, one decision.
- **Hard-deleting on first pass.** If there's no `_gc_trash/` copy or `.disabled` rename, you did it wrong.
- **Treating "old" as "dead".** A skill untouched for 60 days may be seasonal. Age is a signal, not a verdict — that's why a human confirms.
- **Touching anything outside the confirmed target root.** Config GC never wanders into source trees.

## Best Practices

- Run after big additions, not just on a calendar: absorbing a large skill pack is exactly when overlap with existing skills appears.
- When two skills overlap, prefer disabling the one with the weaker trigger description — it's the one that was probably never firing anyway.
- Keep `gc_log.md` forever. It's tiny, and "when did I disable that skill and why" comes up more often than you'd think.

## Related Skills

- `skill-stocktake` — audits skill *quality*; config-gc audits skill *existence*. Run stocktake on what survives GC.
- `security-scan` — a focused, security-only pass over the same directories.
