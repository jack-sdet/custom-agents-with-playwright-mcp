---
mode: "Self-Healing Locator"
description: "Heal drifted locators using a triage artifact written by the Failure Triage agent."
---

Heal from the triage artifact at: ${input:artifactPath:Path to the .triage/*.json artifact}

Follow your standard workflow exactly:

1. **Load the artifact** — read the JSON file at the supplied path.
2. **Validate the gate** — enforce ALL preconditions:
   - File exists and is readable
   - `version == 1`
   - `verdict.heal_recommended == true`
   - `verdict.category == "locator-drift"`
   - `timestamp` is within the last 60 minutes
   - `page_object_file` and `page_url` are non-null

   If ANY precondition fails, REFUSE with a one-line reason and EXIT.

3. **Extract inputs** from the artifact: `test_file`, `page_object_file`, `page_url`, `broken_locators`.
4. **Launch and navigate** — `browser_launch` (chromium, headless=false) → `browser_navigate(page_url)`.
5. **Confirm drift** — `validate_locators` on every locator listed in `broken_locators`.
6. **For each broken locator** — `suggest_locator_fix`. Auto-apply ONLY when `auto_apply_safe == true`. Otherwise present top 3 candidates and PAUSE for confirmation.
7. **Apply the fix** — `fix_locators(test_file, page_object_file)` (no `url` arg; it falls back to the Page Object's `Url` constant).
8. **Re-validate** with `validate_locators`.
9. **Re-run** with `run_test`.
10. **Report** HEALED / REVERTED / ESCALATED with the diff and re-run output. Append a `heal_result` block to the artifact.
11. **Always** `browser_close` at the end.

Do NOT modify the test file. Do NOT modify `BasePage.cs`. Do NOT touch any Page Object other than the one named in the artifact.
