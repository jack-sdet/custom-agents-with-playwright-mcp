---
mode: "Self-Healing Locator"
description: "Heal every triage artifact in .triage/ where heal_recommended is true — sequentially, with per-heal pause for low-confidence picks. Skips application-bug / environment / test-data / unknown."
---

Discover and heal every eligible triage artifact in `.triage/*.json`, in order, one at a time.

# DISCOVERY PHASE

1. List all files matching `.triage/*.json`.
2. For each file, read it and bucket by `verdict.category`:
   - **Eligible** → `verdict.heal_recommended == true` AND `verdict.category == "locator-drift"` AND `timestamp` within last 60 minutes
   - **Skipped** → everything else (record category + reason)
3. Sort eligible artifacts by `timestamp` ascending (oldest first — heal in chronological order).
4. **Show the user a preview table** before doing anything:

   | # | Artifact | test_file | category | confidence | action |
   |---|---|---|---|---|---|
   | 1 | HealableLocatorTests-...json | HealableLocatorTests.cs | locator-drift | 0.95 | will heal |
   | 2 | AmbiguousLocatorTests-...json | AmbiguousLocatorTests.cs | locator-drift | 0.95 | will heal |
   | 3 | ApplicationBugTests-...json | ApplicationBugTests.cs | application-bug | 0.85 | SKIP — gate blocks |
   | 4 | AddToCartTests-...json | AddToCartTests.cs | locator-drift | 0.95 | will heal |

5. ASK: *"Proceed with healing the N eligible artifacts? (y/n)"*. Do NOT proceed without explicit `y`.

# EXECUTION PHASE

For each eligible artifact, **in sequence** (NEVER in parallel):

1. Announce the current heal: *"[i/N] Healing &lt;artifact-name&gt;..."*.
2. Run the standard heal workflow from `/heal` against this artifact:
   - Validate gate (refuse + skip if any precondition fails — record as ESCALATED with reason)
   - `browser_launch` → `browser_navigate(page_url)` → optional auth via `browser_fill`/`browser_click`
   - `validate_locators` → `suggest_locator_fix` (per broken locator)
   - If `auto_apply_safe == true` → apply
   - If `auto_apply_safe == false` → PAUSE and present top 3 candidates → wait for user pick before continuing
   - `fix_locators` → `validate_locators` (re-check) → `run_test`
   - Append `heal_result` to the artifact
   - `browser_close` (always — between heals to keep state clean)
3. Record the outcome: HEALED / MANUAL_HEALED / REVERTED / ESCALATED.
4. **On REVERTED**: ask the user *"Continue with remaining heals? (y/n)"* before moving to the next. A revert often signals a deeper issue worth investigating.
5. Move to the next artifact.

# FINAL SUMMARY

After ALL heals complete (or user aborts), output a single summary table:

| # | Artifact | test_file | Outcome | Notes |
|---|---|---|---|---|
| 1 | HealableLocatorTests-...json | HealableLocatorTests.cs | ✅ HEALED | `#user-name-old` → `#user-name` (auto-applied, confidence 0.95) |
| 2 | AmbiguousLocatorTests-...json | AmbiguousLocatorTests.cs | ✅ MANUAL_HEALED | `input` → `[data-test="username"]` (user picked candidate 1) |
| 3 | ApplicationBugTests-...json | — | ⛔ SKIPPED | Gate blocked: application-bug |
| 4 | AddToCartTests-...json | AddToCartTests.cs | ⚠️ ESCALATED | `#sadsads`: no candidates found |

Then list:
- **Page Objects modified:** comma-separated paths
- **Tests now green:** N of M
- **Tests still failing:** list with reasons (escalated / reverted)
- **Recommended follow-up:** e.g., "Investigate AddToCartPage.cs manually — UsernameInput selector has no DOM match"

# RULES

- All standard `/heal` rules apply unchanged: confidence-gated auto-apply, single Page Object per heal, no test logic changes.
- NEVER parallelize. The MCP server has shared browser state.
- `browser_close` between every heal — do not leave the browser in an unknown state.
- If `.triage/` is empty: respond with *"No triage artifacts found. Run `/triage <test-file>` in the Failure Triage session first."* and EXIT.
- If ALL artifacts are ineligible (e.g., all application-bugs): show the preview table with reasons and EXIT — do not start the execution phase.
- Stale artifacts (>60 min) are SKIPPED with reason "stale — re-run /triage". Do not silently ignore.
