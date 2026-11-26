---
name: skill-stocktake
description: "Use when auditing Claude skills and commands for quality. Supports Quick Scan (changed skills only) and Full Stocktake modes with sequential subagent batch evaluation."
metadata:
  origin: ECC (adapted 2026-08-08 — scan/diff/save logic inlined as documented bash, not shipped as standalone scripts; usage-frequency data is optional and degrades gracefully when absent)
---

# skill-stocktake


Audits all Claude skills (and, where present, commands) using a quality checklist + AI holistic judgment. Supports two modes: Quick Scan for recently changed skills, and Full Stocktake for a complete review.

This version has no bundled `scripts/*.sh` — the original ECC skill shipped `scan.sh`, `quick-diff.sh`, and `save-results.sh`. Their logic (reviewed for safety: pure local file scanning, no network calls) is documented below as bash you run directly with the Bash tool during the audit, rather than as checked-in executables.

## Scope

Targets the following paths **relative to the directory where the audit is invoked**:

| Path | Description |
|------|-------------|
| `~/.claude/skills/` | Global skills (all projects) |
| `{cwd}/.claude/skills/` | Project-level skills (if the directory exists) |

**At the start of Phase 1, explicitly list which paths were found and scanned.**

### Targeting a specific project

To include project-level skills, run from that project's root directory. If the project has no `.claude/skills/` directory, only global skills are evaluated.

## Modes

| Mode | Trigger | Duration |
|------|---------|---------|
| Quick Scan | `results.json` exists (default) | 5–10 min |
| Full Stocktake | `results.json` absent, or explicitly requested | 20–30 min |

**Results cache:** `~/.claude/skill-stocktake-results.json`

## Quick Scan Flow

Re-evaluate only skills that have changed since the last run (5–10 min).

1. Read `~/.claude/skill-stocktake-results.json`.
2. Compute the diff (see "Diff logic" below) between current file mtimes and `evaluated_at`.
3. If no files changed or are new: report "No changes since last run." and stop.
4. Re-evaluate only those changed/new files using the same Phase 2 criteria.
5. Carry forward unchanged skills from previous results.
6. Output only the diff.
7. Save the merged results back (see "Save logic" below).

### Diff logic (replaces `quick-diff.sh`)

For each `.md` file under the global dir (and project dir if present):
- Get its UTC mtime: `date -u -r "$file" +%Y-%m-%dT%H:%M:%SZ`.
- Convert the path to a `~`-relative form for comparison against `results.json` paths.
- If the path is **not** in `results.json`'s `.skills[].path` list → it's new, always include it.
- If the path **is** known → include it only if its mtime is lexically greater than `evaluated_at` (ISO 8601 strings compare correctly this way).
- `evaluated_at` in `results.json` must match `^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$`; if it doesn't (missing/malformed), treat the cache as invalid and fall back to a Full Stocktake.

## Full Stocktake Flow

### Phase 1 — Inventory (replaces `scan.sh`)

For each of the global dir and, if present, the project dir:
- `find "$dir" -name "*.md" -type f | sort`
- For each file, extract `name` and `description` from the YAML frontmatter (the first `---`-delimited block; single-line `key: value` or `key: "value"` — no multi-line YAML blocks) and its UTC mtime.
- Record path (as `~`-relative), name, description, mtime.

Usage-frequency counts (`use_7d` / `use_30d`) are **optional telemetry** from an observations log at `~/.claude/observations.jsonl` (one JSON object per line, `{"tool":"Read","path":...,"timestamp":...}`). This file is not created by default — if it doesn't exist, report `0` for both counts rather than guessing, and say usage data is unavailable rather than implying the skill is unused.

Present the scan summary and inventory table:

```
Scanning:
  found ~/.claude/skills/         (N files)
  found/not found {cwd}/.claude/skills/    (N files / not found — global skills only)
```

| Skill | 7d use | 30d use | Description |
|-------|--------|---------|-------------|

### Phase 2 — Quality Evaluation

Delegate evaluation to a subagent (in Claude Code: the Agent tool with `subagent_type="general-purpose"`; in another harness, whatever sub-task/delegation mechanism is available — or, if none exists, evaluate the batch directly yourself) with the full inventory and checklist:

```text
Evaluate the following skill inventory against the checklist.

[INVENTORY]

[CHECKLIST]

Return JSON for each skill:
{ "verdict": "Keep"|"Improve"|"Update"|"Retire"|"Merge into [X]", "reason": "..." }
```

The evaluator reads each skill, applies the checklist, and returns per-skill JSON:

`{ "verdict": "Keep"|"Improve"|"Update"|"Retire"|"Merge into [X]", "reason": "..." }`

**Chunk guidance:** Process ~20 skills per batch to keep context manageable. Save intermediate results to `results.json` (`status: "in_progress"`) after each chunk.

After all skills are evaluated: set `status: "completed"`, proceed to Phase 3.

**Resume detection:** If `status: "in_progress"` is found on startup, resume from the first unevaluated skill.

Each skill is evaluated against this checklist:

```
- [ ] Content overlap with other skills checked
- [ ] Overlap with MEMORY.md / CLAUDE.md checked
- [ ] Freshness of technical references verified (use web search if tool names / CLI flags / APIs are present)
- [ ] Usage frequency considered
```

Verdict criteria:

| Verdict | Meaning |
|---------|---------|
| Keep | Useful and current |
| Improve | Worth keeping, but specific improvements needed |
| Update | Referenced technology is outdated (verify with a web search) |
| Retire | Low quality, stale, or cost-asymmetric |
| Merge into [X] | Substantial overlap with another skill; name the merge target |

Evaluation is **holistic AI judgment** — not a numeric rubric. Guiding dimensions:
- **Actionability**: code examples, commands, or steps that let you act immediately
- **Scope fit**: name, trigger, and content are aligned; not too broad or narrow
- **Uniqueness**: value not replaceable by MEMORY.md / CLAUDE.md / another skill
- **Currency**: technical references work in the current environment

**Reason quality requirements** — the `reason` field must be self-contained and decision-enabling:
- Do NOT write "unchanged" alone — always restate the core evidence
- For **Retire**: state (1) what specific defect was found, (2) what covers the same need instead
  - Bad: `"Superseded"`
  - Good: `"disable-model-invocation: true already set; superseded by X which covers all the same patterns plus confidence scoring. No unique content remains."`
- For **Merge**: name the target and describe what content to integrate
  - Bad: `"Overlaps with X"`
  - Good: `"42-line thin content; Step 4 of Y already covers the same workflow. Integrate the 'Z' tip as a note in that skill."`
- For **Improve**: describe the specific change needed (what section, what action, target size if relevant)
  - Bad: `"Too long"`
  - Good: `"276 lines; Section 'Framework Comparison' (L80–140) duplicates another skill; delete it to reach ~150 lines."`
- For **Keep** (mtime-only change in Quick Scan): restate the original verdict rationale, do not write "unchanged"
  - Bad: `"Unchanged"`
  - Good: `"mtime updated but content unchanged. Unique reference explicitly relied on elsewhere; no overlap found."`

### Phase 3 — Summary Table

| Skill | 7d use | Verdict | Reason |
|-------|--------|---------|--------|

### Phase 4 — Consolidation

1. **Retire / Merge**: present detailed justification per file before confirming with user:
   - What specific problem was found (overlap, staleness, broken references, etc.)
   - What alternative covers the same functionality (for Retire: which existing skill/rule; for Merge: the target file and what content to integrate)
   - Impact of removal (any dependent skills, MEMORY.md references, or workflows affected)
2. **Improve**: present specific improvement suggestions with rationale:
   - What to change and why (e.g., "trim 430→200 lines because sections X/Y duplicate another skill")
   - User decides whether to act
3. **Update**: present updated content with sources checked
4. Check MEMORY.md line count; propose compression if >100 lines

Actual archive/delete operations should go through `config-gc`'s confirm-each-deletion workflow rather than being done ad hoc here — this skill's job is to produce the verdict, not to silently execute it.

## Results File Schema

`~/.claude/skill-stocktake-results.json`:

**`evaluated_at`**: Must be set to the actual UTC time of evaluation completion.
Obtain via Bash: `date -u +%Y-%m-%dT%H:%M:%SZ`. Never use a date-only approximation like `T00:00:00Z`.

```json
{
  "evaluated_at": "2026-02-21T10:00:00Z",
  "mode": "full",
  "batch_progress": {
    "total": 80,
    "evaluated": 80,
    "status": "completed"
  },
  "skills": {
    "skill-name": {
      "path": "~/.claude/skills/skill-name/SKILL.md",
      "verdict": "Keep",
      "reason": "Concrete, actionable, unique value for X workflow",
      "mtime": "2026-01-15T08:30:00Z"
    }
  }
}
```

### Save logic (replaces `save-results.sh`)

When writing results back:
- Always set `evaluated_at` to the current UTC time (`date -u +%Y-%m-%dT%H:%M:%SZ`), not a value carried over from input.
- If `results.json` doesn't exist yet, create it directly from the new evaluation output plus `evaluated_at`.
- If it exists, merge: new `.skills` entries override existing ones by key; skills not touched in this run are kept as-is; `.mode` and `.batch_progress` are updated only if the current run provides them.
- Write to a temp file first, then move it into place, so a crash mid-write can't corrupt `results.json`.

## Notes

- Evaluation is blind: the same checklist applies to all skills regardless of origin (absorbed from another repo, self-authored, etc.)
- Archive / delete operations always require explicit user confirmation
- No verdict branching by skill origin

## Related Skills

- `config-gc` — executes the Retire/Merge verdicts this skill produces, with its own confirm-each-deletion safety net.
- `context-budget` — audits token *cost*; this skill audits content *quality*. A skill can be cheap but bad, or expensive but excellent — run both.
