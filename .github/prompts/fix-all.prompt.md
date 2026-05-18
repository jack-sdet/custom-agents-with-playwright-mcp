---
description: "Discover all tests, parallel-triage failures via @failure-triage, then parallel-heal locator-drift via @self-healing-locator. One command to fix everything."
agent: "test-automation-architect"
---

# Fix All: Parallel Triage → Parallel Heal

Discover and fix all failing tests in: **${input:testDir:Path to tests directory (default: test_project/Tests/)}**

## Instructions

You are the orchestrator. Use `runSubagent` to dispatch specialist agents in parallel.

### Phase 1 — Discover Tests

1. List all `*Tests.cs` files in the target directory.
2. Report how many tests were found.

### Phase 2 — Parallel Triage

For EACH test file, dispatch a **Failure Triage** subagent using `runSubagent`:

- Agent: `Failure Triage`
- Prompt: "Triage the failing test at: `<path>`. Run the test, classify the failure, write the verdict artifact to `.triage/`, and return: the verdict (category, confidence, heal_recommended), the artifact file path, the broken locators list, the page object file and page URL."

Dispatch ALL triage subagents in the **same tool call block** for parallel execution.

### Phase 3 — Gate Check

Collect all triage results. Build a table:

| Test | Category | Confidence | Heal? | Artifact |
|---|---|---|---|---|

Filter into two buckets:
- **Healable**: `heal_recommended: true` + `category: locator-drift`
- **Not healable**: everything else (report reason: app-bug / environment / test-data / unknown / already-passing)

If nothing is healable, report the table and STOP.

### Phase 4 — Parallel Heal

For EACH healable test, dispatch a **Self-Healing Locator** subagent using `runSubagent`:

- Agent: `Self-Healing Locator`
- Prompt: "Heal from the triage artifact at: `.triage/<artifact-filename>.json`. Follow your standard workflow: load artifact, validate gate, launch browser (use session_id: `heal-<TestName>`), validate locators, suggest fixes, apply fixes, re-run test, report HEALED/REVERTED/ESCALATED."

Dispatch ALL heal subagents in the **same tool call block** for parallel execution. Each gets its own browser session via `session_id`.

### Phase 5 — Final Report

```
┌──────────────────────────────────────────────────────────────┐
│                      FIX-ALL REPORT                          │
├──────────────────────────────────────────────────────────────┤
│ Tests discovered:  <n>                                       │
│ Already passing:   <n>                                       │
│ Healed:            <n>                                       │
│ Escalated:         <n> (not healable)                        │
│ Final green:       <n>/<total>                               │
├──────────────────────────────────────────────────────────────┤
│ Test                     │ Triage         │ Heal    │ Final  │
│ ─────────────────────────┼────────────────┼─────────┼──────  │
│ AddToCartTests.cs        │ passing (1.00) │ SKIP    │ ✅     │
│ HealableLocatorTests.cs  │ drift (0.95)   │ HEALED  │ ✅     │
│ ApplicationBugTests.cs   │ app-bug (0.95) │ SKIP    │ ❌     │
└──────────────────────────────────────────────────────────────┘
```

## Rules

- Always triage before healing — never skip classification.
- Never heal if `heal_recommended` is false.
- Use `runSubagent` for parallel dispatch — not sequential calls.
- Each heal session must use a unique `session_id` to avoid browser collisions.
- Report the artifact path for every triaged test.
- If a subagent errors, record it as ESCALATED and continue with the rest.
