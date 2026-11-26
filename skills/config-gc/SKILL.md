---
name: config-gc
description: Garbage collection for your Claude Code configuration. Periodically scans ~/.claude (skills, agents, memory, hooks, permissions, MCP servers, plugins, caches) for redundant, stale, orphaned, or low-value items, then walks the user through a confirm-each-deletion cleanup. Use when the user says "clean up my config", "config GC", "too many skills", "audit my setup", "my .claude is bloated", or asks for a periodic config review.
metadata:
  origin: ECC (adapted 2026-08-08 — no local logs/hooks assumed, tailored to this machine's ~/.claude and ~/.codex layout)
---

# Config GC — Garbage Collection for Claude Code / Codex Setups


Borrowed from runtime garbage collection: periodically scan for objects that are no longer referenced, redundant, expired, or low-value, and reclaim the space. The critical difference: **here, collection requires a human in the loop. Never delete autonomously.**

This skill is a **manual audit workflow**, not an automated one. It does not assume any pre-installed cleanup hook or scheduler — every command below is meant to be run and reviewed by the agent (you) during the session, with the target directory always confirmed with the user first (default: `~/.claude`, but a project's `.claude/` or `~/.codex` are equally valid targets — see "Applying to ~/.codex" below).

## When to Activate

- The user asks to clean up, audit, or slim down their Claude Code / Codex configuration
- The user complains about too many skills, noisy agents, or slow session startup
- A monthly/periodic config review is due
- After installing a large skill pack (e.g. absorbing skills from another repo), to reconcile overlaps with the existing setup

Do NOT activate for: cleaning project source code (that's refactoring), clearing chat history, or uninstalling Claude Code/Codex itself.

## Design Philosophy

1. **Append-only configs leak.** Skills, agents, memory files, hooks, and permission entries only ever get added. Without periodic review they rot silently.
2. **Regular audits beat one-time purges.** Scan every ~30 days, propose a small batch of candidates each time.
3. **Per-channel strategies.** Each accumulation type (skills, agents, permissions, ...) has its own staleness signals — don't apply one rule everywhere.
4. **Soft-delete first.** Rename to `.disabled` > move to `~/.claude/_gc_trash/` > real deletion. Always keep an undo path.
5. **Forced human-in-the-loop.** Every candidate gets its own `[y/n/skip]` confirmation. No "yes to all" shortcut.
6. **Keep a log.** Every GC run appends to `~/.claude/gc_log.md`: what was touched, why, and how to undo it.

## Scan Channels (~/.claude)

| # | Channel | Path | Staleness / redundancy signals |
|---|---------|------|--------------------------------|
| 1 | Skills | `~/.claude/skills/*/` | Heavily overlapping names; never mentioned in recent conversations; domain mismatch with actual work; broken or empty SKILL.md |
| 2 | Custom subagents | `~/.claude/agents/*.md` | Descriptions that overlap (e.g. two "security review" agents); tools grant broader than the agent needs; never invoked |
| 3 | Memory | `~/.claude/projects/*/memory/*.md` + its index (e.g. `MEMORY.md`) | Multiple index entries for one topic; contents contradicting newer entries; dates that have passed; orphan files missing from the index; sub-100-word fragments that should merge |
| 4 | Hooks | `settings.json` / `settings.local.json` `.hooks`, plus any plugin-provided `hooks/hooks.json` under `~/.claude/plugins/` | Hook entries referencing scripts that no longer exist on disk; hooks that silently duplicate what a plugin already does |
| 5 | Permissions | `permissions.allow` / `permissions.deny` in `settings.json` / `settings.local.json` | Duplicate entries; specific entries already covered by a wildcard (e.g. `Bash(git add *)` when `Bash(*)` is allowed); one-off grants from past experiments (a `curl` to a one-time download URL, a single `qlmanage` repro command, etc.) |
| 6 | Plugins / marketplaces | `~/.claude/plugins/installed_plugins.json`, `~/.claude/plugins/marketplaces/*` | Installed plugins never invoked; marketplaces added for a single plugin that was later removed |
| 7 | MCP servers | `~/.claude.json` `.projects[].mcpServers` or project `.mcp.json` | Servers that fail to connect; functional duplicates; long-unused |
| 8 | Scheduled reminders / jobs | `~/.claude/jobs/` | Fired one-shots older than 30 days; jobs whose target scripts no longer exist |
| 9 | Project/session history | `~/.claude/projects/*/`, `~/.claude/sessions/` | Stale handoff snapshots (check against the `handoff` skill's `.agent/` docs if present); session records superseded by newer state |
| 10 | Runtime caches | `~/.claude/cache/`, `~/.claude/file-history/`, `~/.claude/shell-snapshots/`, `~/.claude/paste-cache/`, `~/.claude/telemetry/`, `~/.claude/downloads/`, `~/.claude/session-env/`, `daemon.log`, `history.jsonl` | Sort by size and mtime; propose items >30 days old and large |
| 11 | Backups | `~/.claude/backups/` | Backup files superseded by a newer backup of the same target |

## Workflow

1. **Confirm the target root** with the user if not already clear from context (default `~/.claude`; could be a project's `.claude/` or `~/.codex`).
2. **Scan** the channels above (or the subset the user names). For each channel, run the relevant read-only commands (examples below) and collect candidates with: path, channel, signal that flagged it, size, last-modified.
3. **Rank** by confidence (broken/orphaned = high; merely old = low) and present as a numbered table. Cap each run at ~20 candidates — GC is periodic, not exhaustive.
4. **Confirm one by one.** For each candidate show the evidence, then ask `[y/n/skip]`. The user can stop at any point.
5. **Soft-delete confirmed items**: prefer `.disabled` rename for skills/agents and `_gc_trash/<date>/` move for files. Permission entries live in JSON (no comments possible): back up the settings file, record each removed entry verbatim in `gc_log.md`, then remove it from the `allow`/`deny` array with `jq`. Only hard-delete when the user explicitly asks.
6. **Log** the run to `~/.claude/gc_log.md`: timestamp, items actioned, undo instructions.
7. **Report**: reclaimed size, channels still healthy, suggested next review date.

## Example Scan Commands

Skills with no matching directory reference anywhere (channel 1) — quick sanity check for empty/broken SKILL.md:

```bash
for d in ~/.claude/skills/*/; do
  f="$d/SKILL.md"
  [[ -f "$f" ]] || echo "BROKEN (no SKILL.md): $d"
  [[ -s "$f" ]] || echo "EMPTY: $f"
done
```

Custom subagents and their declared tool scope (channel 2) — eyeball for over-broad grants:

```bash
for f in ~/.claude/agents/*.md; do
  echo "== $(basename "$f") =="
  awk '/^tools:/{print; exit} /^---$/{c++} c==2{exit}' "$f"
done
```

Redundant permission entries (channel 5) — duplicates, and specific grants shadowed by a wildcard:

```bash
jq -r '.permissions.allow[]' ~/.claude/settings.local.json | sort | uniq -d
if jq -e '.permissions.allow | index("Bash(*)")' ~/.claude/settings.local.json >/dev/null; then
  jq -r '.permissions.allow[]' ~/.claude/settings.local.json \
    | grep '^Bash(' | grep -vF 'Bash(*)'
fi
```

Installed plugins that never appear in recent history (channel 6) — cross-check against `pluginUsage` if tracked in `~/.claude.json`:

```bash
jq -r '.installed_plugins // {} | keys[]' ~/.claude/plugins/installed_plugins.json 2>/dev/null
```

Largest stale caches (channel 10) — `du -k` instead of GNU-only `find -printf`, so it works on macOS/BSD too:

```bash
find ~/.claude/file-history ~/.claude/shell-snapshots ~/.claude/paste-cache -type f -mtime +30 \
  -exec du -k {} + 2>/dev/null | sort -rn | head -20
```

Soft-delete with undo path (capture the date once so the log can't disagree with the directory):

```bash
gc_date=$(date +%Y-%m-%d)
mkdir -p ~/.claude/_gc_trash/$gc_date
mv ~/.claude/skills/dead-skill ~/.claude/_gc_trash/$gc_date/
echo "$(date -Iseconds) moved skills/dead-skill -> _gc_trash/$gc_date/ (undo: mv back)" >> ~/.claude/gc_log.md
```

Removing a confirmed-redundant permission entry (JSON has no comments — back up, log, then edit):

```bash
cp ~/.claude/settings.local.json ~/.claude/settings.local.json.bak
echo "$(date -Iseconds) removed permission entry: Bash(git push) (undo: restore from .bak or re-add)" >> ~/.claude/gc_log.md
jq '.permissions.allow -= ["Bash(git push)"]' ~/.claude/settings.local.json.bak \
  > ~/.claude/settings.local.json
```

## Applying to ~/.codex

The same workflow (confirm-each-deletion, soft-delete, log) applies to a Codex CLI setup, with different paths:

| Channel | Claude Code equivalent | Codex path |
|---|---|---|
| Skills | `~/.claude/skills/*/` | `~/.codex/skills/*/` (each has `SKILL.md` + `agents/openai.yaml`) |
| Config / rules | `CLAUDE.md` | `AGENTS.md`, `~/.codex/config.toml` |
| Session/project history | `~/.claude/projects/`, `~/.claude/sessions/` | `~/.codex/logs_*.sqlite`, `~/.codex/memories_*.sqlite`, `~/.codex/goals_*.sqlite` |
| Plugins | `~/.claude/plugins/` | `~/.codex/plugins/` |
| Caches | `~/.claude/cache/` | `~/.codex/cache/`, `~/.codex/.tmp/` |

Adjust the log location accordingly (e.g. `~/.codex/gc_log.md`) so the two ecosystems don't share one undo trail.

## Anti-Patterns

- **Bulk approval.** Asking "delete all 15? [y/n]" defeats the design. One item, one decision.
- **Hard-deleting on first pass.** If there's no `_gc_trash/` copy or `.disabled` rename, you did it wrong.
- **Treating "old" as "dead".** A skill untouched for 60 days may be seasonal (tax season, quarterly reviews). Age is a signal, not a verdict — that's why a human confirms.
- **Cleaning memory by truncation.** Merging two contradicting memory files requires reading both and keeping the newer truth, not deleting the longer one.
- **Touching anything outside the confirmed target root** (`~/.claude`, a project's `.claude/`, or `~/.codex`). Config GC never wanders into source trees.

## Best Practices

- Run after big additions, not just on a calendar: absorbing a large skill pack is exactly when overlap with existing skills appears.
- When two skills overlap, prefer disabling the one with the weaker trigger description — it's the one that was probably never firing anyway.
- Permission cleanup is the highest-value channel per minute spent: redundant allow-entries make security review harder.
- Keep `gc_log.md` forever. It's tiny, and "when did I disable that hook and why" comes up more often than you'd think.

## Related Skills

- `skill-stocktake` — audits skill *quality*; config-gc audits skill *existence*. Run stocktake on what survives GC.
- `security-scan` — a focused, security-only pass over the same directories (secrets, permissive allow-lists, risky hooks). Pairs well with the permissions channel here.
