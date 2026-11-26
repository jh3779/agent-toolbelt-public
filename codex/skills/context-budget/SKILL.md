---
name: context-budget
description: Audits context window consumption across skills, custom agents, MCP servers, and AGENTS.md/CLAUDE.md rules. Identifies bloat, redundant components, and produces prioritized token-savings recommendations.
metadata:
  origin: ECC (adapted 2026-08-08 — mirrored from the Claude Code version; self-contained manual audit, no dedicated slash command assumed)
---

# Context Budget

Analyze token overhead across every loaded component in a session and surface actionable optimizations to reclaim context space. This is a manual audit performed live in the session — there is no background job or log file backing it; every count below comes from reading the actual files under `~/.codex` (and any project-level `AGENTS.md`/`.claude/`) at scan time.

## When to Use

- Session performance feels sluggish or output quality is degrading
- You've recently added many skills or MCP servers
- You want to know how much context headroom you actually have
- Planning to add more components and need to know if there's room

## How It Works

### Phase 1: Inventory

Scan all component directories and estimate token consumption:

**Skills** (`~/.codex/skills/*/SKILL.md`, plus each skill's `agents/openai.yaml`)
- Count tokens per SKILL.md
- Flag: files >400 lines
- Check for near-duplicate skills (overlapping descriptions/triggers) — these compete for activation and inflate the skill-list context together

**Rules** (`AGENTS.md` chain — project + `~/.codex`-level, and `~/.codex/config.toml` if it carries persistent instructions)
- Count tokens per file in the chain
- Flag: combined total >300 lines
- Detect content that duplicates a skill instead of staying as a short pointer to it

**MCP Servers** (registered in `~/.codex/config.toml` or a project `.mcp.json`)
- Count configured servers and total tool count
- Estimate schema overhead at ~500 tokens per tool
- Flag: servers with many tools, or servers that wrap simple CLI commands already usable via shell (`gh`, `git`, `npm`, etc.)

**Plugins** (`~/.codex/plugins/`)
- Plugin-provided skills count toward the same budget as your own — include them in the tally.

### Phase 2: Classify

Sort every component into a bucket:

| Bucket | Criteria | Action |
|--------|----------|--------|
| **Always needed** | Referenced in AGENTS.md, backs an active workflow, or matches current project type | Keep |
| **Sometimes needed** | Domain-specific, not referenced in AGENTS.md | Consider narrower trigger description |
| **Rarely needed** | No clear trigger match, overlapping content, or no obvious project fit | Remove or hand off to `config-gc` |

### Phase 3: Detect Issues

- **Redundant components** — skills that duplicate each other or duplicate AGENTS.md content
- **MCP over-subscription** — many servers, or servers wrapping CLI tools already available for free via shell
- **AGENTS.md bloat** — verbose explanations, outdated sections, instructions that should live in a skill instead

### Phase 4: Report

Produce the context budget report:

```
Context Budget Report
═══════════════════════════════════════

Total estimated overhead: ~XX,XXX tokens
Effective available context: ~XXX,XXX tokens (XX%)

Component Breakdown:
┌─────────────────┬────────┬───────────┐
│ Component        │ Count  │ Tokens    │
├─────────────────┼────────┼───────────┤
│ Skills           │ N      │ ~X,XXX    │
│ MCP tools        │ N      │ ~XX,XXX   │
│ AGENTS.md        │ N      │ ~X,XXX    │
└─────────────────┴────────┴───────────┘

Issues Found (N):
[ranked by token savings]

Top 3 Optimizations:
1. [action] → save ~X,XXX tokens
2. [action] → save ~X,XXX tokens
3. [action] → save ~X,XXX tokens

Potential savings: ~XX,XXX tokens (XX% of current overhead)
```

## Best Practices

- **Token estimation**: use `words × 1.3` for prose, `chars / 4` for code-heavy files
- **MCP is the biggest lever**: each tool schema costs ~500 tokens; a handful of tool-heavy servers can outweigh all your skills combined
- **Audit after changes**: run after adding any skill or MCP server to catch creep early

## Applying to ~/.claude

The same method applies to a Claude Code setup: swap `~/.codex/skills/` for `~/.claude/skills/*/SKILL.md`, include `~/.claude/agents/*.md` (custom subagents — their `description` frontmatter loads into every Task/Agent invocation, so it's worth its own line item), and AGENTS.md for CLAUDE.md.

## Related Skills

- `config-gc` — once this skill identifies a rarely-needed or redundant component, `config-gc` is the confirm-each-deletion workflow to actually remove it.
- `skill-stocktake` — audits skill *quality*; context-budget audits skill *cost*. Run both.
