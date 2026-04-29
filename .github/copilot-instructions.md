# Copilot Instructions for Playwright MCP Template (C# / NUnit variant)

> This branch (`playwright-mcp-csharp`) generates **Playwright C# (NUnit)** projects (`<Name>Tests.cs` + Page Object `<Name>Page.cs`).

## When Creating Automation Tests

When the user asks to create an automation test, ALWAYS follow this workflow using MCP tools:

### Required Workflow (DO NOT SKIP STEPS)

1. **Launch Browser**
   - Use `browser_launch` (chromium, headless=false)

2. **Navigate to URL**
   - Use `browser_navigate` to the target URL

3. **Inspect Elements on Each Page**
   - Use `inspect_elements` to discover locators
   - Do this for EACH page in the test flow (login, products, cart, etc.)

4. **Generate Page Objects**
   - Use `generate_page_object` for each page
   - Save to `test_project/Pages/` (file name: `<Name>Page.cs`, PascalCase)

5. **Create Test File**
   - Use `create_test` to generate the test
   - Save to `test_project/Tests/` (file name: `<Name>Tests.cs`, PascalCase)

6. **Close Browser**
   - Use `browser_close` when done

7. **Run Test** (if requested)
   - Use `run_test` to execute

### Important Rules

- **NEVER** create page objects or test files directly without first using MCP tools to inspect the actual page
- **ALWAYS** launch browser and navigate before inspecting elements
- **ALWAYS** use discovered locators from `inspect_elements`, not guessed ones
- **WAIT** for user confirmation before running tests

### Example Test Request

When user says: "Create automation test for login"

You should:
1. `browser_launch` → chromium, headless=false
2. `browser_navigate` → to login URL
3. `inspect_elements` → find username, password, button locators
4. `generate_page_object` → create `LoginPage.cs`
5. `create_test` → create `LoginTests.cs`
6. `browser_close`

### Project Structure

```
test_project/
├── Pages/                  ← Page Objects (C#)
│   ├── BasePage.cs
│   └── [Name]Page.cs
├── Tests/                  ← NUnit test fixtures
│   └── [Feature]Tests.cs
├── TestProject.csproj
└── .runsettings
```
