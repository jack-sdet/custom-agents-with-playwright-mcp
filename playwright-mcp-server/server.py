"""
Playwright MCP Server - Intelligent Test Generation and Automation (C# / NUnit variant)
Helps teams without automation experience get started with Microsoft.Playwright + NUnit testing.
Generates Playwright C# projects with NUnit test classes and PageTest-based fixtures.

Tools provided:
- Browser automation (launch, navigate, click, fill, screenshot)
- Project scaffolding (create complete POM project structure)
- Page Object generation (extract elements and create page objects)
- Locator validation (verify locators work before committing)
- Test generation and execution
"""

import asyncio
import json
from typing import Any, Optional
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from tools.browser_tools import BrowserTools, BrowserSessionManager
from tools.element_inspector import ElementInspector
from tools.test_generation import TestGenerator
from tools.test_runner import TestRunner
from tools.project_scaffold import ProjectScaffold
from tools.page_object_generator import PageObjectGenerator, LocatorValidator
from tools.failure_triage import FailureTriage

# Shared session manager for multi-instance browser support
session_manager = BrowserSessionManager()

# Initialize MCP server
server = Server("playwright-mcp")

# Initialize tool modules
browser_tools = BrowserTools(session_manager)
element_inspector = ElementInspector(session_manager)
test_generator = TestGenerator()
test_runner = TestRunner()
project_scaffold = ProjectScaffold()
page_object_generator = PageObjectGenerator(session_manager)
locator_validator = LocatorValidator(session_manager)
failure_triage = FailureTriage()


@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """List all available tools for teams to use."""
    return [
        # ==================== PROJECT SETUP ====================
        Tool(
            name="scaffold_project",
            description="Create a complete Playwright C# (NUnit) Page Object Model project structure with all necessary files (.csproj, .runsettings, appsettings.json, BasePage.cs, SampleTests.cs). Perfect for teams starting automation from scratch.",
            inputSchema={
                "type": "object",
                "properties": {
                    "project_path": {
                        "type": "string",
                        "description": "Directory where the project will be created"
                    },
                    "project_name": {
                        "type": "string",
                        "default": "AutomationTests",
                        "description": "Name of the project (also used as the .NET assembly name and root namespace; PascalCase recommended)"
                    },
                    "base_url": {
                        "type": "string",
                        "description": "Default base URL for tests (e.g., 'https://myapp.com')"
                    }
                },
                "required": ["project_path"]
            }
        ),
        
        # ==================== BROWSER CONTROL ====================
        Tool(
            name="browser_launch",
            description="Launch a new browser instance (headed mode for debugging)",
            inputSchema={
                "type": "object",
                "properties": {
                    "browser_type": {
                        "type": "string",
                        "enum": ["chromium", "firefox", "webkit"],
                        "default": "chromium",
                        "description": "Browser type to launch"
                    },
                    "headless": {
                        "type": "boolean",
                        "default": False,
                        "description": "Run in headless mode (default: False for debugging)"
                    },
                    "session_id": {
                        "type": "string",
                        "description": "Optional session key for multi-instance browser support (default: 'default')"
                    }
                }
            }
        ),
        Tool(
            name="browser_navigate",
            description="Navigate to a URL",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "URL to navigate to"
                    },
                    "session_id": {
                        "type": "string",
                        "description": "Optional session key for multi-instance browser support (default: 'default')"
                    }
                },
                "required": ["url"]
            }
        ),
        Tool(
            name="browser_click",
            description="Click an element on the page",
            inputSchema={
                "type": "object",
                "properties": {
                    "selector": {
                        "type": "string",
                        "description": "CSS selector or text to click"
                    },
                    "session_id": {
                        "type": "string",
                        "description": "Optional session key for multi-instance browser support (default: 'default')"
                    }
                },
                "required": ["selector"]
            }
        ),
        Tool(
            name="browser_fill",
            description="Fill an input field",
            inputSchema={
                "type": "object",
                "properties": {
                    "selector": {
                        "type": "string",
                        "description": "CSS selector for input field"
                    },
                    "value": {
                        "type": "string",
                        "description": "Value to fill"
                    },
                    "session_id": {
                        "type": "string",
                        "description": "Optional session key for multi-instance browser support (default: 'default')"
                    }
                },
                "required": ["selector", "value"]
            }
        ),
        Tool(
            name="browser_screenshot",
            description="Take a screenshot of the current page",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Path to save screenshot"
                    },
                    "session_id": {
                        "type": "string",
                        "description": "Optional session key for multi-instance browser support (default: 'default')"
                    }
                },
                "required": ["path"]
            }
        ),
        Tool(
            name="browser_close",
            description="Close the browser instance",
            inputSchema={
                "type": "object",
                "properties": {
                    "session_id": {
                        "type": "string",
                        "description": "Optional session key for multi-instance browser support (default: 'default')"
                    }
                }
            }
        ),
        Tool(
            name="browser_get_content",
            description="Get the full HTML source of the current page. Essential for inspecting JavaScript-rendered (Angular/React/Vue) pages where extract_elements returns no results.",
            inputSchema={
                "type": "object",
                "properties": {
                    "session_id": {
                        "type": "string",
                        "description": "Optional session key for multi-instance browser support (default: 'default')"
                    }
                }
            }
        ),
        Tool(
            name="browser_evaluate",
            description="Execute JavaScript on the current page and return the result. Use to query dynamic DOM elements (e.g., Angular components) that CSS selectors cannot reach.",
            inputSchema={
                "type": "object",
                "properties": {
                    "script": {
                        "type": "string",
                        "description": "JavaScript expression to evaluate (e.g., \"document.querySelector('button').textContent\")"
                    },
                    "session_id": {
                        "type": "string",
                        "description": "Optional session key for multi-instance browser support (default: 'default')"
                    }
                },
                "required": ["script"]
            }
        ),
        
        # ==================== PAGE OBJECT GENERATION ====================
        Tool(
            name="generate_page_object",
            description="Generate a complete Page Object class by extracting all interactive elements from the current page. Creates locators and interaction methods automatically.",
            inputSchema={
                "type": "object",
                "properties": {
                    "page_name": {
                        "type": "string",
                        "description": "Name for the page object (e.g., 'login', 'checkout', 'product_list')"
                    },
                    "output_path": {
                        "type": "string",
                        "description": "Directory to save the page object .cs file (e.g., './Pages'). File name is derived as '<PageName>Page.cs' (PascalCase). Namespace is auto-derived from the nearest *.csproj."
                    },
                    "url": {
                        "type": "string",
                        "description": "Optional URL to navigate to before extracting elements"
                    },
                    "include_methods": {
                        "type": "boolean",
                        "default": True,
                        "description": "Whether to generate interaction methods (fill, click, etc.)"
                    }
                },
                "required": ["page_name", "output_path"]
            }
        ),
        Tool(
            name="extract_elements",
            description="Extract all interactive elements from the current page with their best locators. Use this to see what elements are available before creating a page object.",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "Optional URL to navigate to before extraction"
                    },
                    "session_id": {
                        "type": "string",
                        "description": "Optional session key for multi-instance browser support (default: 'default')"
                    }
                }
            }
        ),
        
        # ==================== LOCATOR VALIDATION ====================
        Tool(
            name="validate_locators",
            description="Validate that a list of locators work on the current page. Use this to verify locators before committing code.",
            inputSchema={
                "type": "object",
                "properties": {
                    "locators": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of locators to validate (e.g., ['#username', '[name=\"password\"]', 'button.submit'])"
                    },
                    "url": {
                        "type": "string",
                        "description": "Optional URL to navigate to before validation"
                    }
                },
                "required": ["locators"]
            }
        ),
        Tool(
            name="suggest_locator_fix",
            description="Get suggestions to fix a broken locator by finding similar elements on the page",
            inputSchema={
                "type": "object",
                "properties": {
                    "broken_locator": {
                        "type": "string",
                        "description": "The locator that is not working"
                    }
                },
                "required": ["broken_locator"]
            }
        ),
        
        # ==================== ELEMENT INSPECTION ====================
        Tool(
            name="inspect_elements",
            description="Intelligently inspect page and identify elements for a given purpose (e.g., 'login', 'checkout', 'add to cart')",
            inputSchema={
                "type": "object",
                "properties": {
                    "purpose": {
                        "type": "string",
                        "description": "What elements to look for (e.g., 'login form', 'checkout button', 'product list')"
                    },
                    "url": {
                        "type": "string",
                        "description": "Optional URL to navigate to before inspection"
                    }
                },
                "required": ["purpose"]
            }
        ),
        
        # ==================== TEST GENERATION ====================
        Tool(
            name="create_test",
            description="Create a complete Playwright C# (NUnit) test class with page object based on user requirements. Inspects the page, generates a Page Object class (.cs) and an NUnit [TestFixture] inheriting Microsoft.Playwright.NUnit.PageTest.",
            inputSchema={
                "type": "object",
                "properties": {
                    "test_name": {
                        "type": "string",
                        "description": "Name of the test (e.g., 'login', 'checkout')"
                    },
                    "url": {
                        "type": "string",
                        "description": "URL to test"
                    },
                    "steps": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of test steps (e.g., ['Fill username', 'Fill password', 'Click login'])"
                    },
                    "output_path": {
                        "type": "string",
                        "description": "Directory of an existing Playwright C# project (containing the .csproj). Creates 'Tests/<Name>Tests.cs' and 'Pages/<Name>Page.cs'."
                    }
                },
                "required": ["test_name", "url", "steps"]
            }
        ),
        Tool(
            name="run_test",
            description="Run a generated Playwright C# (NUnit) test class via `dotnet test --filter`.",
            inputSchema={
                "type": "object",
                "properties": {
                    "test_file": {
                        "type": "string",
                        "description": "Absolute path to *.cs test file to run (e.g., 'C:/project/Tests/LoginTests.cs')"
                    }
                },
                "required": ["test_file"]
            }
        ),
        Tool(
            name="fix_locators",
            description="Automatically fix broken locators in a test by re-inspecting the page. If `url` is omitted, the URL is read from the Page Object's `Url` constant.",
            inputSchema={
                "type": "object",
                "properties": {
                    "test_file": {
                        "type": "string",
                        "description": "Path to test file with broken locators"
                    },
                    "page_object_file": {
                        "type": "string",
                        "description": "Path to page object file to fix"
                    },
                    "url": {
                        "type": "string",
                        "description": "Optional URL to re-inspect. Falls back to the `Url` constant declared in the Page Object .cs file."
                    }
                },
                "required": ["test_file", "page_object_file"]
            }
        ),

        # ==================== FAILURE TRIAGE (self-healing gate) ====================
        Tool(
            name="classify_failure",
            description="Classify a failed `dotnet test` run into locator-drift | application-bug | environment | test-data | unknown. Used as the gate before invoking the self-healing locator agent. Returns `heal_recommended` (bool) - only true for high-confidence locator drift with no assertion failures present.",
            inputSchema={
                "type": "object",
                "properties": {
                    "test_output": {
                        "type": "string",
                        "description": "Raw stdout/stderr from `run_test` (the `output` field)."
                    },
                    "screenshot_path": {
                        "type": "string",
                        "description": "Optional path to a failure screenshot (passed through unmodified)."
                    },
                    "page_html": {
                        "type": "string",
                        "description": "Optional rendered HTML of the failing page for additional DOM-based hints."
                    }
                },
                "required": ["test_output"]
            }
        )
    ]


@server.call_tool()
async def handle_call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool execution."""
    try:
        result = None
        
        # ==================== PROJECT SETUP ====================
        if name == "scaffold_project":
            result = await project_scaffold.create_project(
                project_path=arguments["project_path"],
                project_name=arguments.get("project_name", "AutomationTests"),
                base_url=arguments.get("base_url")
            )
        
        # ==================== BROWSER TOOLS ====================
        elif name == "browser_launch":
            result = await browser_tools.launch(
                browser_type=arguments.get("browser_type", "chromium"),
                headless=arguments.get("headless", False),
                session_id=arguments.get("session_id")
            )
        elif name == "browser_navigate":
            result = await browser_tools.navigate(arguments["url"], session_id=arguments.get("session_id"))
        elif name == "browser_click":
            result = await browser_tools.click(arguments["selector"], session_id=arguments.get("session_id"))
        elif name == "browser_fill":
            result = await browser_tools.fill(arguments["selector"], arguments["value"], session_id=arguments.get("session_id"))
        elif name == "browser_screenshot":
            result = await browser_tools.screenshot(arguments["path"], session_id=arguments.get("session_id"))
        elif name == "browser_close":
            result = await browser_tools.close(session_id=arguments.get("session_id"))
        elif name == "browser_get_content":
            content = await browser_tools.get_page_content(session_id=arguments.get("session_id"))
            result = {
                "status": "Content retrieved" if content else "Browser not launched",
                "content": content,
                "success": content is not None
            }
        elif name == "browser_evaluate":
            value = await browser_tools.evaluate(arguments["script"], session_id=arguments.get("session_id"))
            result = {
                "status": "Evaluation successful",
                "result": value,
                "success": True
            }
        
        # ==================== PAGE OBJECT GENERATION ====================
        elif name == "generate_page_object":
            result = await page_object_generator.generate_page_object(
                page_name=arguments["page_name"],
                output_path=arguments["output_path"],
                url=arguments.get("url"),
                include_methods=arguments.get("include_methods", True)
            )
        elif name == "extract_elements":
            if "url" in arguments and arguments["url"]:
                await browser_tools.navigate(arguments["url"], session_id=arguments.get("session_id"))
            result = await page_object_generator._extract_all_elements(session_id=arguments.get("session_id"))
            result = {
                "status": "Elements extracted",
                "elements": result[:50],  # Limit to 50 for readability
                "total_count": len(result),
                "success": True
            }
        
        # ==================== LOCATOR VALIDATION ====================
        elif name == "validate_locators":
            result = await locator_validator.validate_locators(
                locators=arguments["locators"],
                url=arguments.get("url")
            )
        elif name == "suggest_locator_fix":
            result = await locator_validator.suggest_fix(arguments["broken_locator"])
        
        # ==================== ELEMENT INSPECTION ====================
        elif name == "inspect_elements":
            if "url" in arguments and arguments["url"]:
                await browser_tools.navigate(arguments["url"], session_id=arguments.get("session_id"))
            result = await element_inspector.inspect(arguments["purpose"], session_id=arguments.get("session_id"))
        
        # ==================== TEST GENERATION ====================
        elif name == "create_test":
            result = await test_generator.create_test(
                test_name=arguments["test_name"],
                url=arguments["url"],
                steps=arguments["steps"],
                browser_tools=browser_tools,
                element_inspector=element_inspector,
                output_path=arguments.get("output_path")
            )
        
        # ==================== TEST RUNNER ====================
        elif name == "run_test":
            result = await test_runner.run_test(arguments["test_file"])
        
        elif name == "fix_locators":
            result = await test_runner.fix_locators(
                test_file=arguments["test_file"],
                page_object_file=arguments["page_object_file"],
                url=arguments.get("url"),
                browser_tools=browser_tools,
                element_inspector=element_inspector
            )

        # ==================== FAILURE TRIAGE ====================
        elif name == "classify_failure":
            result = failure_triage.classify(
                test_output=arguments["test_output"],
                screenshot_path=arguments.get("screenshot_path"),
                page_html=arguments.get("page_html"),
            )

        else:
            result = {"error": f"Unknown tool: {name}"}
        
        return [TextContent(type="text", text=json.dumps(result, indent=2))]
    
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}, indent=2))]


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="playwright-mcp",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
