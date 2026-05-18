# Playwright MCP Server — C# (NUnit) Variant

**Intelligent Test Generation and Automation for Teams using Model Context Protocol**

> 🔀 **Branch:** `playwright-mcp-csharp` — generates **Microsoft.Playwright + NUnit (C#)** projects.
> Other variants: [`main`](../../tree/main) (Python / pytest) · [`playwright-mcp-typescript`](../../tree/playwright-mcp-typescript) (Playwright Test / TypeScript)

This custom MCP server helps teams without automation experience get started with **Microsoft.Playwright + NUnit (C#)** testing. It provides AI-powered browser automation, project scaffolding, Page Object generation, and test creation.

## 🚀 Quick Start for Teams

### Clone & Setup

```powershell
# 1. Clone the repository
git clone https://github.com/pjmilant_amadeus/playwright-mcp-template.git
cd playwright-mcp-template

# 2. Create Python virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r playwright-mcp-server/requirements.txt

# 4. Install Playwright browser
playwright install chromium
```

### Start the MCP Server

1. Open the folder in **VS Code**
2. Reload window: `Ctrl+Shift+P` → "Developer: Reload Window"
3. Open **Configure Tools** (gear icon ⚙️ in Chat panel)
4. Click ▶️ **Start** next to "mcp-playwright-automation"
5. Start using the tools in **Copilot Chat**!

---

## 🎯 Who Is This For?

Teams that:
- Don't have automation testing experience
- Want to quickly start a Playwright test automation project
- Need help creating Page Object Models
- Want AI-assisted element detection and locator generation

## ✨ Features

### 🚀 Project Scaffolding
- Create a complete Playwright C# (NUnit) project structure in one command
- Generates `<Project>.csproj`, `.runsettings`, `appsettings.json`, `BasePage.cs`, `SampleTests.cs`
- Ready-to-run automation framework

### 📄 Page Object Generation
- Auto-extract all interactive elements from any page
- Generate complete Page Object classes with locators
- Create interaction methods (fill, click, select)
- Best-practice locator strategies (data-testid > id > name > text)

### ✅ Locator Validation
- Verify locators work before committing code
- Get suggestions to fix broken locators
- Avoid flaky tests from the start

### 🔍 Smart Element Detection
- Find elements by purpose (e.g., "login form", "checkout button")
- AI-powered relevance scoring
- Multiple locator suggestions per element

### 🧪 Test Generation & Execution
- Create tests from natural language descriptions
- Run tests with `dotnet test`
- Auto-fix broken locators

## 📁 Project Structure

```
MCP-Template/
├── .vscode/
│   └── mcp.json                 ← VS Code MCP configuration
│
├── playwright-mcp-server/       ← YOUR CUSTOM MCP SERVER
│   ├── server.py                ← Main server (tool definitions)
│   ├── requirements.txt
│   └── tools/
│       ├── browser_tools.py     ← Browser automation
│       ├── element_inspector.py ← Smart element detection
│       ├── page_object_generator.py ← POM generation + locator validation
│       ├── project_scaffold.py  ← Project structure creation
│       ├── test_generation.py   ← Test file generation
│       └── test_runner.py       ← Test execution & fixing
│
├── test_project/                ← Sample Playwright C# (NUnit) project (TestProject.csproj, Pages/*.cs, Tests/*.cs)
├── README.md
└── USAGE.md
```

## 🛠️ Installation

### 1. Install Python Dependencies

```powershell
cd playwright-mcp-server
pip install -r requirements.txt
```

### 2. Install Playwright Browsers

```powershell
playwright install chromium
```

### 3. Configure VS Code

The `.vscode/mcp.json` file is already configured:

```json
{
  "servers": {
    "mcp-playwright-automation": {
      "type": "stdio",
      "command": "${workspaceFolder}/.venv/Scripts/python.exe",
      "args": ["${workspaceFolder}/playwright-mcp-server/server.py"]
    }
  }
}
```

### 4. Start the Server

1. Open VS Code in this workspace
2. Reload window (`Ctrl+Shift+P` → "Developer: Reload Window")
3. Open Configure Tools (gear icon in Chat panel)
4. Click **Start** next to "mcp-playwright-automation"

## 🔧 Available Tools

### Project Setup
| Tool | Description |
|------|-------------|
| `scaffold_project` | Create complete POM project structure with all necessary files |

### Browser Control
| Tool | Description |
|------|-------------|
| `browser_launch` | Launch Chromium/Firefox/WebKit (headed or headless) |
| `browser_navigate` | Navigate to a URL |
| `browser_click` | Click an element |
| `browser_fill` | Fill an input field |
| `browser_screenshot` | Take a screenshot |
| `browser_close` | Close the browser |

### Page Object Generation
| Tool | Description |
|------|-------------|
| `generate_page_object` | Auto-generate C# Page Object class (`<Name>Page.cs`) from current page |
| `extract_elements` | Get all interactive elements with best locators |

### Locator Validation
| Tool | Description |
|------|-------------|
| `validate_locators` | Verify locators work on the page |
| `suggest_locator_fix` | Get suggestions to fix broken locators |

### Element Inspection
| Tool | Description |
|------|-------------|
| `inspect_elements` | Find elements by purpose (e.g., "login form") |

### Test Generation & Execution
| Tool | Description |
|------|-------------|
| `create_test` | Create NUnit `[TestFixture]` test class with `<Name>Page.cs` page object |
| `run_test` | Run tests via `dotnet test --filter` |
| `fix_locators` | Auto-fix broken locators in C# page objects |

## 🚀 Quick Start Examples

### 1. Create Automation Test from Test Steps (Recommended Workflow)

Simply provide test steps and the MCP server will:
- Launch browser and navigate
- Inspect elements to find locators
- Generate page objects automatically
- Create complete test file
- Run the tests

**Example prompt:**
> "Create automation test for these steps:
> 1. Open browser and go to https://www.saucedemo.com/v1/ - Login page is displayed
> 2. Enter username standard_user
> 3. Enter password secret_sauce  
> 4. Click Login button - User is redirected to Products page
> 5. Locate Sauce Labs Backpack product
> 6. Click Add to cart button - Button changes to Remove
> 7. Observe cart badge shows 1 item
> 8. Click shopping cart icon - Navigate to Your Cart page
> 9. Verify product is listed with correct name, price, quantity"

**What gets generated:**
```
test_project/
├── Pages/
│   └── AddToCartPage.cs     ← Login + Products + Cart locators & actions
├── Tests/
│   └── AddToCartTests.cs    ← Complete E2E test
├── TestProject.csproj
└── .runsettings
```

### 2. Simple Login Test

> "Create login automation test for valid user in https://www.saucedemo.com/"

### 3. Create a New Automation Project

> "Use scaffold_project to create a new automation project in C:/Projects/my-app-tests with base URL https://myapp.com"

### 4. Generate a Page Object

> "Launch browser, navigate to https://myapp.com/login, then generate a page object called 'login' and save it to ./pages"

### 5. Validate Locators

> "Validate these locators on https://myapp.com/login: #username, #password, button[type='submit']"

## 🔄 Demo Workflow for Teams

### To showcase to other teams:

1. **Discard all test files** in `test_project/` folder
2. **Send a prompt** with test steps (paste from Azure DevOps Test Cases)
3. **Watch the automation** - browser opens, elements inspected, files generated
4. **Tests run automatically** - see results in terminal

### Demo prompts that work great:
- "Create automation test" + attach/paste test steps image
- "Create login test for https://www.saucedemo.com/"
- "Generate page object for the login page at https://example.com"

## 💡 Best Practices

### Page Object Model Structure
- **Base Page**: Common methods (navigate, wait, screenshot)
- **Page Objects**: One per page with locators + actions + verifications
- **Tests**: Clean test methods that use page objects

### Locator Strategy (Priority)
1. `data-testid` - Best, most stable
2. `id` - Good if unique
3. `name` - Good for form fields
4. `CSS selectors` - Flexible
5. `text content` - Last resort

## 📖 Detailed Usage

See [USAGE.md](USAGE.md) for:
- Complete workflow examples
- Troubleshooting guide
- Best practices
- Advanced usage

## 🏗️ Architecture

```
┌─────────────────────┐
│   VS Code Copilot   │  (MCP Client)
│      Chat           │
└──────────┬──────────┘
           │ JSON-RPC over stdio
           ▼
┌─────────────────────┐
│  Playwright MCP     │  (Your Server)
│      Server         │
└──────────┬──────────┘
           │
    ┌──────┼──────┬──────────┐
    ▼      ▼      ▼          ▼
┌────────┐ ┌─────────┐ ┌──────────┐ ┌──────────┐
│Browser │ │Page Obj │ │ Project  │ │  Test    │
│Control │ │Generator│ │Scaffold  │ │Generator │
└────────┘ └─────────┘ └──────────┘ └──────────┘
```

## 📋 Requirements

- **MCP Server runtime:** Python 3.8+, MCP SDK 0.9.0+, Playwright (Python) 1.40.0+ — used for live browser inspection by the MCP tools.
- **Generated test projects:** .NET SDK 8.0+, Microsoft.Playwright 1.45+, NUnit 4.x, PowerShell (`pwsh`) for the one-time `playwright.ps1 install` step.
- VS Code with GitHub Copilot.

## 🤝 For Teams

This MCP server is designed to be shared across teams:

1. **Clone this template** to your team's repository
2. **Update paths** in `.vscode/mcp.json` if needed
3. **Share with team members** - they just need to start the server
4. **Use Copilot Chat** to generate automation projects and tests

## 📜 License

MIT License
