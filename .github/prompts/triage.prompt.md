---
mode: "Failure Triage"
description: "Triage a failing Playwright C# (NUnit) test: run it, classify the failure, and write a verdict artifact for the Self-Healing Locator agent."
---

Triage the failing test at: ${input:testFile:Path to the failing test (e.g., test_project/Tests/AddToCartTests.cs)}

Follow your standard workflow exactly:

1. **Run the test** — call `run_test` on the supplied path; capture `output` and `locator_errors`.
2. **Capture failure context** (best-effort):
   - `browser_screenshot` → `.triage/<TestClassName>-<UTC-timestamp>.png`
   - `browser_get_content` → `.triage/<TestClassName>-<UTC-timestamp>.html`
3. **Classify** — call `classify_failure` with `test_output`, `screenshot_path`, `page_html`.
4. **Resolve the Page Object path** — infer from the test file name (e.g., `AddToCartTests.cs` → `AddToCartPage.cs`). Read the `Url` constant from it.
5. **Write the verdict artifact** to `.triage/<TestClassName>-<UTC-timestamp>.json` using the v1 schema.
6. **Report** in the standard 5-section output, ending with the copy-pasteable Healer command:

   > Switch to the **Self-Healing Locator** session and run:
   > `/heal .triage/<artifact-filename>.json`

Do NOT modify any source files. Do NOT call `fix_locators`, `generate_page_object`, or any browser-mutation tool.
