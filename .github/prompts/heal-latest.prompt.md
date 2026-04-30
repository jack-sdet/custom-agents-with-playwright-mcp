---
mode: "Self-Healing Locator"
description: "Heal using the most recent triage artifact in .triage/ — convenience wrapper for the common case."
---

Find and heal from the **most recent** triage artifact in `.triage/*.json`.

Steps:

1. **Discover** — list all files matching `.triage/*.json`. Sort by filename descending (the timestamp suffix sorts naturally). Pick the newest.
2. **Confirm with the user** — display the picked filename, the `verdict.category`, the `verdict.heal_recommended` flag, the `timestamp`, and the `test_file`. ASK: *"Heal from this artifact? (y/n)"*. Do NOT proceed without an explicit `y`.
3. **If confirmed**: execute the standard heal workflow from `/heal` against the chosen artifact.
4. **If `.triage/` is empty or missing**: respond with *"No triage artifacts found. Run `/triage <test-file>` in the Failure Triage session first."* and EXIT.

All other rules from `/heal` apply unchanged: gate validation, confidence-gated auto-apply, single Page Object per invocation, browser_close at end.
