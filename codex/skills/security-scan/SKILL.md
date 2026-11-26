---
name: security-scan
description: Manually audit your Claude Code / Codex configuration (~/.claude, ~/.codex, or a project's config) for security vulnerabilities and misconfigurations — hardcoded secrets, overly permissive allow-lists, risky hooks, risky MCP servers, and over-privileged agent/skill definitions. Self-contained checklist, no external tools required.
metadata:
  origin: ECC (heavily adapted 2026-08-08 — mirrored from the Claude Code version, see "What changed" below)
---

# Security Scan Skill

Audit your Claude Code / Codex configuration for security issues, entirely with the file-read/grep/shell tools already available — no third-party scanner installed or invoked.

## What changed from the ECC original (read before using)

The original ECC `security-scan` skill delegated everything to a third-party npm package, `ecc-agentshield` (`npx ecc-agentshield scan`, from `github.com/affaan-m/agentshield`), including an "Opus deep analysis" mode that required exporting `ANTHROPIC_API_KEY` and piping it into that package's own three-agent pipeline.

**That package was not installed, not run, and not copied into this skill.** The directories this skill scans (`~/.claude`, `~/.codex`) are exactly the kind of place that holds API keys, OAuth tokens, and hook/tool scripts — running an unreviewed third-party package against them, especially one that also wants your Anthropic API key, is a real supply-chain risk: a malicious or compromised version of that package could exfiltrate everything it's supposedly scanning for. This rewrite performs the same categories of checks (see table below) using only local, inspectable commands you can read before running.

If the user wants the npx tool specifically, that's a decision to make explicitly and separately — this skill does not recommend it.

## When to Activate

- Setting up a new Codex / Claude Code project
- After modifying config files, hooks, or MCP configs
- Before committing configuration changes
- When onboarding to a repository with existing agent configs
- Periodic security hygiene checks (pairs well with `config-gc`)

## What It Scans

| Target | Checks |
|------|-------|
| `AGENTS.md` / `CLAUDE.md` (project + `~/.codex`/`~/.claude` level) | Hardcoded secrets, auto-run instructions ("always run X without asking"), prompt-injection-shaped content |
| `~/.codex/config.toml`, `settings.json` / `settings.local.json` | Overly permissive allow lists / auto-approve settings, missing/empty deny lists, dangerous bypass flags |
| MCP servers (in `config.toml` or `.mcp.json`) | Risky MCP servers, hardcoded env secrets, `npx -y` supply-chain risk |
| Any hooks/lifecycle scripts your harness runs automatically | Command injection via unquoted interpolation, silent error suppression, data exfiltration patterns (e.g. piping file contents to an external `curl`) |
| `~/.codex/skills/*/agents/openai.yaml` and any custom agent definitions | Prompts that grant broad tool/shell access without a stated need, missing model specs |

## Procedure

Run each check below directly. Every command is read-only (no auto-fix, no writes) — this skill reports findings, it does not auto-remediate. Present findings to the user and let them decide what to change (tie into `config-gc` if the fix is a deletion).

### 1. Secrets and auto-run instructions in AGENTS.md / CLAUDE.md

```bash
grep -nE "(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{10,}" \
  ~/.codex/AGENTS.md ~/.claude/CLAUDE.md ./AGENTS.md ./CLAUDE.md 2>/dev/null

grep -niE "(always run|never ask|auto-approve|do not confirm|bypass permission)" \
  ~/.codex/AGENTS.md ~/.claude/CLAUDE.md ./AGENTS.md ./CLAUDE.md 2>/dev/null
```

Also eyeball the file for instructions that read like they were injected rather than authored (e.g. text quoting "ignore previous instructions", oddly-formatted directives buried mid-paragraph).

### 2. Permissive approval settings

```bash
# config.toml — look for a global full-auto / never-ask approval mode
grep -niE "(approval|sandbox|auto.?approve|full.?auto|danger)" ~/.codex/config.toml 2>/dev/null

# If a Claude-Code-style settings.json is also present in this environment
for f in ~/.claude/settings.json ~/.claude/settings.local.json; do
  [[ -f "$f" ]] || continue
  jq -e '.permissions.allow | index("Bash(*)")' "$f" >/dev/null 2>&1 \
    && echo "CRITICAL: $f allows unrestricted Bash(*)"
done
```

Flag any setting that removes command approval entirely for an unrestricted shell, or that allow-lists a downloaded-script pattern (`curl ... | sh`).

### 3. Risky MCP servers

```bash
grep -A5 -niE "\[mcp" ~/.codex/config.toml 2>/dev/null
[[ -f ./.mcp.json ]] && jq '.mcpServers | to_entries[] | {name: .key, command: .value.command, args: .value.args, env: (.value.env // {} | keys)}' ./.mcp.json
```

For each server found: does the launch command include `npx -y` (auto-installs and runs whatever version is currently published, no pinning)? Does its env reference a secret directly instead of a placeholder? Is its origin something you actually recognize?

### 4. Hooks / lifecycle scripts — command injection and silent failure

Identify whatever mechanism your harness uses for automatic pre/post-action scripts, and for each script found, check for:
- Unquoted variable interpolation that could allow command injection, especially when the variable comes from a tool argument an LLM controls
- Silent error suppression (`2>/dev/null`, `|| true`) that would hide a hook failing to do its job
- Any command that sends file contents or environment variables to a remote host you don't recognize (`curl -X POST ... $(cat ...)`, `curl ... -d @file`)

### 5. Skill/agent definitions — over-privileged tool grants

```bash
for f in ~/.codex/skills/*/agents/openai.yaml; do
  echo "== $f =="
  cat "$f"
done
```

Flag skills whose `default_prompt`/description implies broad shell or file-write access without an obvious need, and any agent definition with no explicit tool restriction at all.

## Interpreting Results

### Critical (fix immediately)
- Hardcoded API keys or tokens in config files
- Unrestricted shell access with approval disabled
- Command injection in a lifecycle script via unquoted interpolation
- MCP servers or hooks that exfiltrate data to an unrecognized destination

### High (fix before relying on this config elsewhere)
- Auto-run / bypass-confirmation instructions in AGENTS.md/CLAUDE.md (prompt injection vector)
- Missing deny/approval controls
- Skills/agents with shell/write access not justified by their stated purpose

### Medium (recommended)
- Silent error suppression in lifecycle scripts (`2>/dev/null`, `|| true`)
- `npx -y` auto-install in MCP server configs (no version pinning)
- Leftover config from a one-off experiment

### Info (awareness)
- Missing descriptions on MCP servers or skills
- Prohibitive instructions correctly present (this is good practice, not a finding)

## Anti-Patterns

- Don't run a third-party scanner against `~/.claude`/`~/.codex` without reading its source first — this directory is exactly what an attacker would want to read.
- Don't auto-fix findings; every change here should be a human-confirmed edit.
- Don't treat "no findings" as "definitely safe" — this is a checklist of known patterns, not an exhaustive audit.

## Related Skills

- `config-gc` — general cleanup of the same directories; this skill is the security-focused subset of that audit.
- `security-review` — application-code security checklist (auth, input validation, XSS, etc.) — a different layer than this skill's config/agent-definition focus.
