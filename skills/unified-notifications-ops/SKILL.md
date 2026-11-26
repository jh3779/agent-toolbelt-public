---
name: unified-notifications-ops
description: Operate notifications as one coherent workflow across GitHub, Linear, desktop alerts, hooks, and connected communication surfaces (e.g. Slack, Discord, email). Use when the real problem is alert routing, deduplication, escalation, or inbox collapse.
metadata:
  origin: ECC
---

# Unified Notifications Ops

Use this skill when the real problem is not a missing ping. The real problem is a fragmented notification system.

The job is to turn scattered events into one operator surface with:
- clear severity
- clear ownership
- clear routing
- clear follow-up action

## When to Use

- the user wants a unified notification lane across GitHub, Linear, local hooks, desktop alerts, chat, or email
- CI failures, review requests, issue updates, and operator events are arriving in disconnected places
- the current setup creates noise instead of action
- the user wants to consolidate overlapping notification branches or backlog proposals into one coherent lane
- the workspace already has hooks, scripts, or bots, but no coherent notification policy

## Preferred Surface

Start from what already exists in the user's own environment:
- GitHub issues, PRs, reviews, comments, and CI
- Linear issue/project movement
- local hook events and session lifecycle signals
- desktop notification primitives
- connected chat/bot surfaces the user already runs (e.g. a Slack or Discord bot, a notification script)
- connected email/chat surfaces when they actually exist

Prefer routing through channels and automation the user already has — an existing hook, script, or bot — over telling the user to adopt a brand-new external notification product. Swap in whatever concrete channel exists in the user's environment (desktop notification, Slack, Discord, email, SMS, etc.); the workflow below is channel-agnostic by design.

## Non-Negotiable Rules

- never expose tokens, secrets, webhook secrets, or internal identifiers
- separate:
  - event source
  - severity
  - routing channel
  - operator action
- default to digest-first when interruption cost is unclear
- do not fan out every event to every channel
- if the real fix is better issue triage, hook policy, or project flow, say so explicitly

## Event Pipeline

Treat the lane as:

1. **Capture** the event
2. **Classify** urgency and owner
3. **Route** to the correct channel
4. **Collapse** duplicates and low-signal churn
5. **Attach** the next operator action

The goal is fewer, better notifications.

## Default Severity Model

| Class | Examples | Default handling |
| --- | --- | --- |
| Critical | broken default-branch CI, security issue, blocked release, failed deploy | interrupt now |
| High | review requested, failing PR, owner-blocking handoff | same-day alert |
| Medium | issue state changes, notable comments, backlog movement | digest or queue |
| Low | repeat successes, routine churn, redundant lifecycle markers | suppress or fold |

If the workspace has no severity model, build one before proposing automation.

## Workflow

### 1. Inventory the current surface

List:
- event sources
- current channels
- existing hooks/scripts/bots that emit alerts
- duplicate paths for the same event
- silent failure cases where important things are not being surfaced

Call out what the user's own tooling already owns (existing hooks, bots, scripts) before proposing anything new.

### 2. Decide what deserves interruption

For each event family, answer:
- who needs to know?
- how fast do they need to know?
- should this interrupt, batch, or just log?

Use these defaults:
- interrupt for release, CI, security, and owner-blocking events
- digest for medium-signal updates
- log-only for telemetry and low-signal lifecycle markers

### 3. Collapse duplicates before adding channels

Look for:
- the same PR event appearing in GitHub, Linear, and local logs
- repeated hook notifications for the same failure
- comments or status churn that should be summarized instead of forwarded raw
- channels that duplicate each other without adding a better action path

Prefer:
- one canonical summary
- one owner
- one primary channel
- one fallback path

### 4. Design the workflow

For each real notification need, define:
- **source**
- **gate**
- **shape**: immediate alert, digest, queue, or dashboard-only
- **channel**: the concrete destination in the user's environment (desktop notification, Slack, Discord, email, etc.)
- **action**

Prefer, in order:
- an existing skill or script the user already has, for operator triage
- a hook or scheduled job, for automatic emission/enforcement
- an agent, for delegated classification
- a new integration (webhook/connector) only when a real bridge is missing

### 5. Return an action-biased design

End with:
- what to keep
- what to suppress
- what to merge
- what to build or wire up next

## Output Format

```text
CURRENT SURFACE
- sources
- channels
- duplicates
- gaps

EVENT MODEL
- critical
- high
- medium
- low

ROUTING PLAN
- source -> channel (name the actual channel: desktop notification, Slack, Discord, email, etc.)
- why
- operator owner

CONSOLIDATION
- suppress
- merge
- canonical summaries

NEXT MOVE
- skill / hook / agent / integration
- exact workflow to build next, targeting a channel the user already has
```

## Recommendation Rules

- prefer one strong lane over many weak ones
- prefer digests for medium and low-signal updates
- prefer hooks or scheduled jobs when the signal should emit automatically
- prefer operator skills when the work is triage, routing, and review-first decision-making
- if the root cause is backlog/PR coordination rather than alerts, say so explicitly and fix triage/flow first, before layering more notification plumbing on top
- if the user first needs a plain inventory of what sources and channels exist, do that inventory before designing routing
- if desktop notifications are enough, do not invent an unnecessary external bridge

## Good Use Cases

- "We have GitHub, Linear, and local hook alerts, but no single operator flow"
- "Our CI failures are noisy and people ignore them"
- "I want one notification policy across all my tools (e.g. Claude Code, other CLIs, my bots)"
- "Figure out what should interrupt versus land in a digest"
- "Collapse overlapping notification ideas into one canonical lane"

## Related Concepts

These map to skill names from the original ECC catalog this skill was adapted from. If your own environment doesn't have skills by these names, treat them as concepts/next steps rather than literal invocations:
- a workspace/source-surface audit skill, if you first need a full inventory of sources and channels
- a project/backlog-flow skill, when the root cause is PR/issue coordination rather than alerting
- a GitHub-operations skill, for issue/PR/CI automation itself
- a knowledge-base or notes skill, if the notification pain is really about capturing information, not routing it
- a billing/customer-ops skill, if the notification pain is billing/customer operations rather than engineering
