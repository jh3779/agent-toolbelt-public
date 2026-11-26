---
name: context-budget
description: Audits Claude Code context window consumption across custom agents, skills, MCP servers, and CLAUDE.md rules. Identifies bloat, redundant components, and produces prioritized token-savings recommendations.
metadata:
  origin: ECC (adapted 2026-08-08 — self-contained manual audit, no dedicated /context-budget command assumed)
---

# Context Budget


Analyze token overhead across every loaded component in a Claude Code session and surface actionable optimizations to reclaim context space. This is a manual audit performed live in the session — there is no background job or log file backing it; every count below comes from reading the actual files under `~/.claude` (and any project-level `.claude/`) at scan time.

## When to Use

- Session performance feels sluggish or output quality is degrading
- You've recently added many skills, agents, or MCP servers
- You want to know how much context headroom you actually have
- Planning to add more components and need to know if there's room
- The user asks to "audit context budget" or similar, with no dedicated slash command required

## How It Works

### Phase 1: Inventory

Scan all component directories and estimate token consumption:

**Custom agents** (`~/.claude/agents/*.md`, plus any project `.claude/agents/*.md`)
- Count lines and tokens per file (words × 1.3)
- Extract `description` frontmatter length
- Flag: files >200 lines (heavy), description >30 words (bloated frontmatter — every extra word here loads into every Task/Agent invocation, not just when the agent runs)

**Skills** (`~/.claude/skills/*/SKILL.md`, plus project `.claude/skills/*/SKILL.md`)
- Count tokens per SKILL.md
- Flag: files >400 lines
- Check for near-duplicate skills (overlapping `description` triggers) — these compete for the same activation and inflate the skill-list context together

**CLAUDE.md rules** (project + user-level, e.g. `~/.claude/CLAUDE.md` and any project `CLAUDE.md` chain)
- Count tokens per file in the chain
- Flag: combined total >300 lines
- Detect content that duplicates a skill or agent instead of staying as a short pointer to it

**MCP Servers** (`.mcp.json`, or servers registered in `~/.claude.json` under a project's `mcpServers`)
- Count configured servers and total tool count
- Estimate schema overhead at ~500 tokens per tool
- Flag: servers with >20 tools, servers that wrap simple CLI commands already usable via Bash (`gh`, `git`, `npm`, etc.)

**Plugins** (`~/.claude/plugins/installed_plugins.json` and their `skills/`/`agents/` contents)
- Plugin-provided skills and agents count toward the same budget as your own — include them in the tally, not just self-authored ones.

### Phase 2: Classify

Sort every component into a bucket:

| Bucket | Criteria | Action |
|--------|----------|--------|
| **Always needed** | Referenced in CLAUDE.md, backs an active workflow, or matches current project type | Keep |
| **Sometimes needed** | Domain-specific, not referenced in CLAUDE.md | Consider on-demand activation / narrower trigger description |
| **Rarely needed** | No clear trigger match, overlapping content, or no obvious project fit | Remove or hand off to `config-gc` |

### Phase 3: Detect Issues

Identify the following problem patterns:

- **Bloated agent descriptions** — description >30 words in frontmatter loads into every Task/Agent tool invocation
- **Heavy agents** — files >200 lines inflate Task/Agent tool context on every spawn
- **Redundant components** — skills that duplicate agent logic, CLAUDE.md sections that duplicate a skill
- **MCP over-subscription** — many servers, or servers wrapping CLI tools already available for free via Bash
- **CLAUDE.md bloat** — verbose explanations, outdated sections, instructions that should live in a skill instead

### Phase 4: Report

Produce the context budget report:

```
Context Budget Report
═══════════════════════════════════════

Total estimated overhead: ~XX,XXX tokens
Context model: Claude (current session model's window)
Effective available context: ~XXX,XXX tokens (XX%)

Component Breakdown:
┌─────────────────┬────────┬───────────┐
│ Component        │ Count  │ Tokens    │
├─────────────────┼────────┼───────────┤
│ Custom agents    │ N      │ ~X,XXX    │
│ Skills           │ N      │ ~X,XXX    │
│ MCP tools        │ N      │ ~XX,XXX   │
│ CLAUDE.md        │ N      │ ~X,XXX    │
└─────────────────┴────────┴───────────┘

Issues Found (N):
[ranked by token savings]

Top 3 Optimizations:
1. [action] → save ~X,XXX tokens
2. [action] → save ~X,XXX tokens
3. [action] → save ~X,XXX tokens

Potential savings: ~XX,XXX tokens (XX% of current overhead)
```

In verbose mode, additionally output per-file token counts, line-by-line breakdown of the heaviest files, specific redundant lines between overlapping components, and the MCP tool list with per-tool schema size estimates.

## Examples

**Basic audit**
```
User: audit my context budget
Skill: Scans setup → 5 custom agents (2,100 tokens), 12 skills (5,800), N MCP tools, 1 CLAUDE.md (400)
       Flags: any heavy agent (>200 lines), any MCP server wrapping a CLI tool already usable via Bash
       Top saving: [specific component] → -X,XXX tokens
```

**Pre-expansion check**
```
User: I want to add 5 more MCP servers, do I have room?
Skill: Current overhead X% → adding 5 servers (~N tools) would add ~X,000 tokens → pushes to Y% overhead
       Recommendation: [specific trim] first to stay under a healthy margin
```

## Best Practices

- **Token estimation**: use `words × 1.3` for prose, `chars / 4` for code-heavy files
- **MCP is the biggest lever**: each tool schema costs ~500 tokens; a 30-tool server costs more than all your skills combined
- **Agent descriptions are loaded always**: even if the agent is never invoked, its description field is present in every Task/Agent tool context
- **Verbose mode for debugging**: use when you need to pinpoint the exact files driving overhead, not for regular audits
- **Audit after changes**: run after adding any agent, skill, or MCP server to catch creep early

## Applying to ~/.codex

The same method applies to a Codex CLI setup: swap `~/.claude/agents/` for any Codex sub-agent definitions, `~/.claude/skills/` for `~/.codex/skills/*/SKILL.md` (note Codex skills also carry an `agents/openai.yaml` — count it too, it's small but not free), and CLAUDE.md for `AGENTS.md` / `~/.codex/config.toml`. Codex doesn't expose an MCP-tool-count table the same way Claude Code does — approximate by listing configured MCP servers in `config.toml` and counting their advertised tools if known.

## Related Skills

- `config-gc` — once this skill identifies a rarely-needed or redundant component, `config-gc` is the confirm-each-deletion workflow to actually remove it.
- `skill-stocktake` — audits skill *quality* (is this skill any good); context-budget audits skill *cost* (how many tokens does it cost every session). Run both — a skill can pass one and fail the other.
