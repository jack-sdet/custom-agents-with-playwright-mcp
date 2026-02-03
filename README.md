# Playwright MCP Server

**Intelligent Test Generation and Automation for Teams using Model Context Protocol**

This custom MCP server helps teams without automation experience get started with Playwright testing. It provides AI-powered browser automation, project scaffolding, Page Object generation, and test creation.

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
4. Click ▶️ **Start** next to "playwright-automation"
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
- Create complete POM project structure in one command
- Generates conftest.py, pytest.ini, base_page.py, sample tests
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
- Run tests with pytest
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
├── test_project/                ← Sample test project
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
    "playwright-automation": {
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
4. Click **Start** next to "playwright-automation"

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
| `generate_page_object` | Auto-generate Page Object class from current page |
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
| `create_test` | Create test file with page object |
| `run_test` | Run tests with pytest |
| `fix_locators` | Auto-fix broken locators |

## 🚀 Quick Start Examples

### 1. Create a New Automation Project

In Copilot Chat, say:
> "Use scaffold_project to create a new automation project in C:/Projects/my-app-tests with base URL https://myapp.com"

### 2. Generate a Page Object

> "Launch browser, navigate to https://myapp.com/login, then generate a page object called 'login' and save it to ./pages"

### 3. Validate Locators

> "Validate these locators on https://myapp.com/login: #username, #password, button[type='submit']"

### 4. Create a Complete Test

> "Create a login test for https://myapp.com with steps: Fill username, Fill password, Click submit"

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

- Python 3.8+
- VS Code with GitHub Copilot
- MCP SDK 0.9.0+
- Playwright 1.40.0+
- Pytest 7.4.0+

## 🤝 For Teams

This MCP server is designed to be shared across teams:

1. **Clone this template** to your team's repository
2. **Update paths** in `.vscode/mcp.json` if needed
3. **Share with team members** - they just need to start the server
4. **Use Copilot Chat** to generate automation projects and tests

## 📜 License

MIT License
