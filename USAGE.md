# How to Use Playwright MCP Server (C# / NUnit Variant)

Complete guide to using the Playwright MCP Server for teams starting **Microsoft.Playwright + NUnit (C#)** automation.

> 🔀 This branch (`playwright-mcp-csharp`) generates **C#** Playwright projects with NUnit. For Python (pytest) see [`main`](../../tree/main); for TypeScript see [`playwright-mcp-typescript`](../../tree/playwright-mcp-typescript).

## Table of Contents
- [Getting Started](#getting-started)
- [Available Tools](#available-tools)
- [Workflow Examples](#workflow-examples)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)

---

## Getting Started

### Starting the Server

1. **Open VS Code** in the MCP-Template workspace
2. **Reload Window**: `Ctrl+Shift+P` → "Developer: Reload Window"
3. **Open Configure Tools**: Click the gear icon ⚙️ in Chat panel
4. **Start Server**: Click ▶️ next to "playwright-automation"

### Using the Tools

Once the server is running, open **GitHub Copilot Chat** and describe what you want to do. The AI will automatically use the appropriate tools.

---

## Available Tools

### 1. scaffold_project ⭐ (Start Here!)

**Create a complete automation project structure.**

Perfect for teams starting from scratch.

**Example:**
> "Create a new automation project in C:/Projects/my-tests for https://myapp.com"

**What it creates:**
```
MyTests/
├── Pages/
│   └── BasePage.cs        ← Base class for all page objects
├── Tests/
│   └── SampleTests.cs     ← Sample NUnit test fixture (inherits PageTest)
├── Utils/
│   └── Helpers.cs         ← Utility functions
├── Fixtures/
├── Data/
├── TestResults/
├── MyTests.csproj         ← .NET project file
├── .runsettings           ← Test runner parameters
├── appsettings.json       ← Runtime configuration
├── .gitignore
└── README.md              ← Project documentation
```

---

### 2. browser_launch

**Launch a browser instance.**

**Example:**
> "Launch a browser" or "Launch Firefox in headless mode"

**Options:**
- `browser_type`: chromium (default), firefox, webkit
- `headless`: false (default - visible browser), true

---

### 3. browser_navigate

**Navigate to a URL.**

**Example:**
> "Navigate to https://example.com/login"

---

### 4. browser_click / browser_fill

**Interact with elements on the page.**

**Examples:**
> "Click the submit button"
> "Fill the username field with 'testuser'"

---

### 5. browser_screenshot

**Capture the current page.**

**Example:**
> "Take a screenshot and save it to ./screenshots/login.png"

---

### 6. browser_close

**Close the browser when done.**

**Example:**
> "Close the browser"

---

### 7. generate_page_object ⭐ (Key Tool!)

**Auto-generate a complete Page Object class from the current page.**

This is one of the most powerful tools - it extracts all elements and creates a ready-to-use Page Object.

**Example:**
> "Generate a page object called 'login' from https://myapp.com/login and save it to ./pages"

**What it generates:**
```csharp
using Microsoft.Playwright;

namespace MyTests.Pages;

public class LoginPage : BasePage
{
    public string Path { get; } = "/login";

    public ILocator UsernameInput { get; }
    public ILocator PasswordInput { get; }
    public ILocator BtnSubmit { get; }
    public ILocator ForgotPasswordLink { get; }

    public LoginPage(IPage page) : base(page)
    {
        UsernameInput = page.Locator("#username");
        PasswordInput = page.Locator("#password");
        BtnSubmit = page.Locator("button[type='submit']");
        ForgotPasswordLink = page.Locator("text=\"Forgot Password?\"");
    }

    public Task EnterUsernameAsync(string text) => UsernameInput.FillAsync(text);
    public Task EnterPasswordAsync(string password) => PasswordInput.FillAsync(password);
    public Task ClickSubmitAsync() => BtnSubmit.ClickAsync();
}
```

---

### 8. extract_elements

**Get all interactive elements from the current page.**

Use this before creating a page object to see what's available.

**Example:**
> "Extract all elements from https://myapp.com/checkout"

**Returns:**
```json
{
  "elements": [
    {"tagName": "input", "id": "email", "locator": "#email"},
    {"tagName": "button", "text": "Continue", "locator": "text=Continue"},
    ...
  ]
}
```

---

### 9. validate_locators ⭐ (Important!)

**Verify locators work before committing code.**

Prevents flaky tests by validating locators against the actual page.

**Example:**
> "Validate these locators on https://myapp.com/login: #username, #password, button[type='submit']"

**Returns:**
```json
{
  "passed": 3,
  "failed": 0,
  "results": [
    {"locator": "#username", "status": "found", "valid": true},
    {"locator": "#password", "status": "found", "valid": true},
    {"locator": "button[type='submit']", "status": "found", "valid": true}
  ]
}
```

---

### 10. suggest_locator_fix

**Get suggestions to fix a broken locator.**

**Example:**
> "The locator '#login-btn' isn't working. Suggest a fix."

**Returns:**
```json
{
  "broken_locator": "#login-btn",
  "suggested_alternatives": [
    "[data-testid='login-button']",
    "button.login-submit",
    "text=Sign In"
  ]
}
```

---

### 11. inspect_elements

**Find elements for a specific purpose.**

**Example:**
> "Inspect elements for login functionality on https://myapp.com"

**Returns elements relevant to "login":** username input, password input, submit button, etc.

---

### 12. create_test

**Create a complete test with page object.**

**Example:**
> "Create a checkout test for https://shop.com with steps: Add to cart, View cart, Fill shipping, Submit order"

**Generates:**
- `Pages/CheckoutPage.cs` - Page Object with locators and methods
- `Tests/CheckoutTests.cs` - NUnit `[TestFixture]` with all steps

---

### 13. run_test

**Execute an NUnit test class via `dotnet test --filter`.**

**Example:**
> "Run the test Tests/LoginTests.cs"

---

### 14. fix_locators

**Automatically fix broken locators in a `*.cs` page object by re-inspecting the page.**

**Example:**
> "Fix the locators in Pages/LoginPage.cs using https://myapp.com/login"

---

## Workflow Examples

### Example 1: Create Test from Azure DevOps Test Steps (Recommended!)

This is the most powerful workflow - just paste your test steps and get complete automation!

**Step 1: Provide Test Steps**

Simply paste or describe your test steps in Copilot Chat:

> "Create automation test for these steps:
> 1. Open browser and go to https://www.saucedemo.com/v1/ - Login page is displayed
> 2. Enter username standard_user - Username is accepted
> 3. Enter password secret_sauce - Password is accepted
> 4. Click Login button - User is redirected to Products page
> 5. Locate Sauce Labs Backpack - Product name, price, and Add to cart button visible
> 6. Click Add to cart button - Button changes to Remove
> 7. Observe cart badge (top right) - Shows 1 item
> 8. Click shopping cart icon - Navigate to Your Cart page
> 9. Verify product in cart - Name, price, quantity (1) displayed"

**What the MCP Server Does:**
1. 🚀 Launches browser
2. 📍 Navigates to the URL
3. 🔍 Inspects elements to find locators
4. 📄 Generates page objects (login_page.py, products_page.py, cart_page.py)
5. ✅ Creates test file with all 9 steps automated
6. ▶️ Runs the test

**Generated Files:**
```
test_project/
├── Pages/
│   └── AddToCartPage.cs        # Locators: #user-name, #password, #login-button, #add-to-cart-sauce-labs-backpack, .cart_item, ...
└── Tests/
    └── AddToCartTests.cs       # Complete E2E test matching all steps
```

**Generated Test Code Example:**
```csharp
using Microsoft.Playwright;
using Microsoft.Playwright.NUnit;
using NUnit.Framework;
using TestProject.Pages;

namespace TestProject.Tests;

[TestFixture]
public class AddToCartTests : PageTest
{
    [Test]
    [Category("Smoke")]
    public async Task AddProductToCartAsync()
    {
        var addToCartPage = new AddToCartPage(Page);

        // Step 1: Open browser and go to login page
        await addToCartPage.NavigateAsync();
        Assert.That(await addToCartPage.IsLoginPageDisplayedAsync(), Is.True);

        // Step 2-3: Enter credentials
        await addToCartPage.EnterUsernameAsync("standard_user");
        await addToCartPage.EnterPasswordAsync("secret_sauce");

        // Step 4: Click Login
        await addToCartPage.ClickLoginAsync();
        Assert.That(await addToCartPage.IsProductsPageDisplayedAsync(), Is.True);

        // Step 5-6: Add product to cart
        await addToCartPage.ClickAddToCartBackpackAsync();
        Assert.That(await addToCartPage.IsRemoveButtonVisibleAsync(), Is.True);

        // Step 7: Verify cart badge
        Assert.That(await addToCartPage.GetCartBadgeCountAsync(), Is.EqualTo("1"));

        // Step 8-9: Go to cart and verify
        await addToCartPage.ClickShoppingCartAsync();
        Assert.That(await addToCartPage.IsCartPageDisplayedAsync(), Is.True);
    }
}
```

---

### Example 2: Simple Login Test

**Prompt:**
> "Create login automation test for valid user in https://www.saucedemo.com/"

**Generated Files:**
- `Pages/BasePage.cs` - Base class
- `Pages/LoginPage.cs` - Login page object
- `Tests/LoginTests.cs` - Login test fixture

---

### Example 3: New Team Starting Automation

**Step 1: Create Project Structure**
> "Create an automation project in C:/Projects/webapp-tests for https://webapp.com"

**Step 2: Launch Browser and Explore**
> "Launch browser and navigate to https://webapp.com/login"

**Step 3: Generate Login Page Object**
> "Generate a page object called 'login' and save to ./pages"

**Step 4: Create Login Test**
> "Create a login test with steps: Enter username, Enter password, Click login button"

**Step 5: Run and Validate**
> "Run the test Tests/LoginTests.cs"

---

### Example 2: Adding Tests to Existing Project

**Step 1: Navigate to Page**
> "Launch browser and go to https://myapp.com/checkout"

**Step 2: Extract Elements First**
> "Extract all elements from this page"

**Step 3: Generate Page Object**
> "Generate a page object called 'checkout' with all these elements"

**Step 4: Validate Key Locators**
> "Validate these locators: #email, #address, #card-number, button.submit"

---

### Example 3: Fixing Failing Tests

**Problem:** Test fails with "locator not found"

**Step 1: Re-inspect Page**
> "Navigate to https://myapp.com/login and inspect elements for login"

**Step 2: Get Fix Suggestions**
> "The locator '#old-username' isn't working. Suggest a fix."

**Step 3: Auto-fix**
> "Fix locators in Pages/LoginPage.cs using https://myapp.com/login"

---

## Best Practices

### 1. Start with scaffold_project
Always create a proper project structure first. It sets up:
- `BasePage` abstract class with common async methods
- `.csproj` with Microsoft.Playwright + NUnit + adapters wired up
- `.runsettings` with `BASE_URL`, `HEADLESS`, `SLOW_MO`, `BROWSER` parameters
- `appsettings.json` for runtime configuration
- Organized folder structure (`Pages/`, `Tests/`, `Utils/`, `Fixtures/`, `Data/`)

### 2. Use generate_page_object
Don't manually write locators! Let the tool:
- Extract all elements automatically
- Choose best locator strategies
- Generate interaction methods

### 3. Validate Locators Before Committing
Use `validate_locators` to verify:
- Locators actually work
- No multiple matches (strict mode)
- Elements are visible

### 4. One Page Object Per Page
```
✅ login_page.py
✅ checkout_page.py
✅ product_page.py
❌ all_pages.py
```

### 5. Descriptive Names
```
✅ "Create user_registration test"
✅ "Generate checkout page object"
❌ "Create test1"
```

---

## Troubleshooting

### Server Not Starting

**Check:**
1. Python environment is activated
2. Dependencies installed: `pip install -r requirements.txt`
3. Playwright browsers installed: `playwright install chromium`

**Fix:**
```powershell
cd playwright-mcp-server
pip install -r requirements.txt
playwright install chromium
```

---

### "Browser not launched" Error

**Solution:** The browser needs to be launched first.
> "Launch browser and navigate to https://myapp.com"

---

### Locators Not Found

**Solutions:**
1. Use `validate_locators` to check what works
2. Use `suggest_locator_fix` for alternatives
3. Use `extract_elements` to see available elements

---

### Page Object Not Generating Methods

**Check:** Make sure `include_methods` is true (default)
> "Generate page object 'login' with methods"

---

### Test Files Not Created

**Check:**
1. Output path exists or will be created
2. No permission issues
3. Check the response for error messages

---

## Running Tests Manually

After generation, run tests directly:

```powershell
cd test_project
pytest tests/test_login.py -v

# Run with visible browser
pytest tests/ -v --headed

# Run specific markers
pytest tests/ -m smoke -v
```

---

## Summary

**🎯 Key Tools for Teams:**

1. **scaffold_project** - Start here! Creates complete project structure
2. **generate_page_object** - Auto-generates Page Objects from any page
3. **validate_locators** - Verify locators work before committing
4. **extract_elements** - See what's available on a page

**🚀 Quick Workflow:**

1. Create project with `scaffold_project`
2. Navigate to page with `browser_navigate`
3. Generate Page Objects with `generate_page_object`
4. Validate with `validate_locators`
5. Create tests with `create_test`
6. Run with `run_test`

That's it! Your team is now ready to automate. 🎉
