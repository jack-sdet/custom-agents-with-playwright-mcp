"""
Project Scaffold - Create complete automation project structure
Helps teams without automation experience set up a proper test project.
"""

import os
from typing import Any, Dict, Optional
from pathlib import Path


class ProjectScaffold:
    """Creates complete automation project structures following best practices."""
    
    def __init__(self):
        """Initialize project scaffold."""
        pass
    
    async def create_project(
        self,
        project_path: str,
        project_name: str = "automation_tests",
        base_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a complete Page Object Model test project structure.
        
        Args:
            project_path: Where to create the project
            project_name: Name of the project
            base_url: Default base URL for tests
            
        Returns:
            Creation status with file paths
        """
        try:
            root = Path(project_path) / project_name
            
            # Create directory structure
            directories = {
                "pages": root / "pages",
                "tests": root / "tests",
                "utils": root / "utils",
                "fixtures": root / "fixtures",
                "data": root / "data",
                "reports": root / "reports",
            }
            
            for name, dir_path in directories.items():
                dir_path.mkdir(parents=True, exist_ok=True)
            
            # Create files
            files_created = []
            
            # 1. pytest.ini
            pytest_ini = root / "pytest.ini"
            pytest_ini.write_text(self._generate_pytest_ini(base_url), encoding='utf-8')
            files_created.append(str(pytest_ini))
            
            # 2. conftest.py
            conftest = root / "conftest.py"
            conftest.write_text(self._generate_conftest(base_url), encoding='utf-8')
            files_created.append(str(conftest))
            
            # 3. requirements.txt
            requirements = root / "requirements.txt"
            requirements.write_text(self._generate_requirements(), encoding='utf-8')
            files_created.append(str(requirements))
            
            # 4. Base page class
            base_page = directories["pages"] / "base_page.py"
            base_page.write_text(self._generate_base_page(), encoding='utf-8')
            files_created.append(str(base_page))
            
            # 5. __init__.py files
            for name, dir_path in directories.items():
                init_file = dir_path / "__init__.py"
                init_file.touch(exist_ok=True)
                files_created.append(str(init_file))
            
            # 6. Sample test file
            sample_test = directories["tests"] / "test_sample.py"
            sample_test.write_text(self._generate_sample_test(), encoding='utf-8')
            files_created.append(str(sample_test))
            
            # 7. README for the project
            readme = root / "README.md"
            readme.write_text(self._generate_readme(project_name, base_url), encoding='utf-8')
            files_created.append(str(readme))
            
            # 8. Utils - common helpers
            helpers = directories["utils"] / "helpers.py"
            helpers.write_text(self._generate_helpers(), encoding='utf-8')
            files_created.append(str(helpers))
            
            return {
                "status": "Project created successfully",
                "project_path": str(root),
                "directories": {k: str(v) for k, v in directories.items()},
                "files_created": files_created,
                "next_steps": [
                    f"1. cd {root}",
                    "2. pip install -r requirements.txt",
                    "3. playwright install",
                    "4. pytest tests/ -v"
                ],
                "success": True
            }
            
        except Exception as e:
            return {
                "status": "Project creation failed",
                "error": str(e),
                "success": False
            }
    
    def _generate_pytest_ini(self, base_url: Optional[str]) -> str:
        """Generate pytest.ini configuration."""
        base_url_line = f"\nbase_url = {base_url}" if base_url else ""
        return f'''[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short --strict-markers
markers =
    smoke: Smoke tests - quick validation
    regression: Full regression tests
    login: Login related tests
    checkout: Checkout flow tests{base_url_line}

# Playwright specific
asyncio_mode = auto
'''
    
    def _generate_conftest(self, base_url: Optional[str]) -> str:
        """Generate conftest.py with fixtures."""
        base_url_fixture = f'    return "{base_url}"' if base_url else '    return request.config.getoption("--base-url", default="http://localhost:3000")'
        
        return f'''"""
Pytest Configuration and Fixtures
Auto-generated by Playwright MCP Server
"""

import pytest
from playwright.sync_api import Page, Browser, BrowserContext, sync_playwright
from typing import Generator


def pytest_addoption(parser):
    """Add custom command line options."""
    parser.addoption(
        "--base-url",
        action="store",
        default="{base_url or 'http://localhost:3000'}",
        help="Base URL for tests"
    )
    parser.addoption(
        "--headed",
        action="store_true",
        default=False,
        help="Run tests in headed mode"
    )
    parser.addoption(
        "--slow-mo",
        action="store",
        default=0,
        type=int,
        help="Slow down operations by specified milliseconds"
    )


@pytest.fixture(scope="session")
def browser_type_launch_args(request):
    """Configure browser launch arguments."""
    return {{
        "headless": not request.config.getoption("--headed"),
        "slow_mo": request.config.getoption("--slow-mo")
    }}


@pytest.fixture(scope="session")
def base_url(request) -> str:
    """Get base URL for tests."""
{base_url_fixture}


@pytest.fixture(scope="function")
def page(browser: Browser, base_url: str) -> Generator[Page, None, None]:
    """Create a new page for each test."""
    context = browser.new_context(base_url=base_url)
    page = context.new_page()
    
    # Set default timeout
    page.set_default_timeout(30000)
    page.set_default_navigation_timeout(30000)
    
    yield page
    
    # Cleanup
    context.close()


@pytest.fixture(scope="session")
def browser() -> Generator[Browser, None, None]:
    """Launch browser once per test session."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        yield browser
        browser.close()


@pytest.fixture
def screenshot_on_failure(page: Page, request):
    """Take screenshot on test failure."""
    yield
    if request.node.rep_call.failed:
        page.screenshot(path=f"reports/{{request.node.name}}_failure.png")


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Hook to capture test results for screenshot fixture."""
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{{rep.when}}", rep)
'''
    
    def _generate_requirements(self) -> str:
        """Generate requirements.txt."""
        return '''# Playwright Test Automation Requirements
# Auto-generated by Playwright MCP Server

# Core Testing
pytest>=7.4.0
pytest-playwright>=0.4.3
pytest-asyncio>=0.21.0

# Playwright
playwright>=1.40.0

# Reporting
pytest-html>=4.0.0
allure-pytest>=2.13.0

# Utilities
python-dotenv>=1.0.0
faker>=20.0.0

# Optional: API Testing
requests>=2.31.0
'''
    
    def _generate_base_page(self) -> str:
        """Generate base page class."""
        return '''"""
Base Page Class - Foundation for all Page Objects
All page objects should inherit from this class.
"""

from playwright.sync_api import Page, expect, Locator
from typing import Optional


class BasePage:
    """Base class for all page objects with common functionality."""
    
    def __init__(self, page: Page):
        """
        Initialize base page.
        
        Args:
            page: Playwright page instance
        """
        self.page = page
        self.timeout = 30000  # Default timeout in milliseconds
    
    def navigate(self, path: str = ""):
        """
        Navigate to a path relative to base URL.
        
        Args:
            path: Relative path (e.g., '/login', '/products')
        """
        self.page.goto(path)
        self.wait_for_page_load()
    
    def wait_for_page_load(self):
        """Wait for page to be fully loaded."""
        self.page.wait_for_load_state("domcontentloaded")
    
    def get_title(self) -> str:
        """Get page title."""
        return self.page.title()
    
    def get_url(self) -> str:
        """Get current URL."""
        return self.page.url
    
    # Common Element Interactions
    
    def click(self, selector: str):
        """
        Click an element.
        
        Args:
            selector: CSS selector or text
        """
        self.page.click(selector)
    
    def fill(self, selector: str, text: str):
        """
        Fill an input field.
        
        Args:
            selector: CSS selector
            text: Text to fill
        """
        self.page.fill(selector, text)
    
    def get_text(self, selector: str) -> str:
        """
        Get text content of an element.
        
        Args:
            selector: CSS selector
            
        Returns:
            Element text content
        """
        return self.page.text_content(selector) or ""
    
    def is_visible(self, selector: str) -> bool:
        """
        Check if element is visible.
        
        Args:
            selector: CSS selector
            
        Returns:
            True if visible
        """
        return self.page.is_visible(selector)
    
    def wait_for_element(self, selector: str, timeout: Optional[int] = None):
        """
        Wait for element to be visible.
        
        Args:
            selector: CSS selector
            timeout: Optional timeout in milliseconds
        """
        self.page.wait_for_selector(selector, timeout=timeout or self.timeout)
    
    def take_screenshot(self, name: str):
        """
        Take a screenshot.
        
        Args:
            name: Screenshot file name
        """
        self.page.screenshot(path=f"reports/{name}.png")
    
    # Assertions using Playwright expect
    
    def expect_visible(self, selector: str):
        """Assert element is visible."""
        expect(self.page.locator(selector)).to_be_visible()
    
    def expect_text(self, selector: str, text: str):
        """Assert element has specific text."""
        expect(self.page.locator(selector)).to_have_text(text)
    
    def expect_url_contains(self, text: str):
        """Assert URL contains text."""
        expect(self.page).to_have_url(f"*{text}*")
'''
    
    def _generate_sample_test(self) -> str:
        """Generate sample test file."""
        return '''"""
Sample Test File
Demonstrates the testing patterns and structure.
"""

import pytest
from pages.base_page import BasePage


class TestSample:
    """Sample test class demonstrating test structure."""
    
    @pytest.mark.smoke
    def test_page_loads(self, page):
        """Verify the page loads successfully."""
        base = BasePage(page)
        base.navigate("/")
        
        # Verify page loaded
        assert base.get_title() != ""
    
    @pytest.mark.smoke
    def test_page_has_content(self, page):
        """Verify page has expected content."""
        base = BasePage(page)
        base.navigate("/")
        
        # Page should be loaded
        base.wait_for_page_load()
        
        # URL should be valid
        assert base.get_url() is not None


# Example of how to structure a login test
# Uncomment and modify for your application

# from pages.login_page import LoginPage
#
# class TestLogin:
#     """Login functionality tests."""
#     
#     @pytest.mark.login
#     def test_valid_login(self, page):
#         """Test login with valid credentials."""
#         login = LoginPage(page)
#         login.navigate()
#         login.enter_username("testuser")
#         login.enter_password("password123")
#         login.click_login()
#         
#         # Assert login was successful
#         login.expect_url_contains("/dashboard")
'''
    
    def _generate_readme(self, project_name: str, base_url: Optional[str]) -> str:
        """Generate README.md."""
        return f'''# {project_name}

Playwright Test Automation Project - Auto-generated by Playwright MCP Server

## Project Structure

```
{project_name}/
├── pages/           # Page Object Model classes
│   └── base_page.py # Base class for all pages
├── tests/           # Test files
│   └── test_sample.py
├── utils/           # Helper utilities
├── fixtures/        # Test data fixtures
├── data/            # Test data files
├── reports/         # Test reports and screenshots
├── conftest.py      # Pytest fixtures
├── pytest.ini       # Pytest configuration
└── requirements.txt # Python dependencies
```

## Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Install Playwright browsers:**
   ```bash
   playwright install
   ```

3. **Run tests:**
   ```bash
   # Run all tests
   pytest tests/ -v
   
   # Run smoke tests only
   pytest tests/ -v -m smoke
   
   # Run with headed browser
   pytest tests/ -v --headed
   
   # Run with slow motion (debugging)
   pytest tests/ -v --headed --slow-mo=500
   ```

## Creating Page Objects

1. Create a new file in `pages/` folder (e.g., `login_page.py`)
2. Inherit from `BasePage`
3. Define locators as class attributes
4. Create methods for page interactions

Example:
```python
from pages.base_page import BasePage

class LoginPage(BasePage):
    # Locators
    USERNAME_INPUT = "#username"
    PASSWORD_INPUT = "#password"
    LOGIN_BUTTON = "button[type='submit']"
    
    def __init__(self, page):
        super().__init__(page)
        self.path = "/login"
    
    def enter_username(self, username: str):
        self.fill(self.USERNAME_INPUT, username)
    
    def enter_password(self, password: str):
        self.fill(self.PASSWORD_INPUT, password)
    
    def click_login(self):
        self.click(self.LOGIN_BUTTON)
```

## Best Practices

1. **One page object per page/component**
2. **Keep locators as class constants**
3. **Use descriptive method names**
4. **Group tests by feature**
5. **Use pytest markers for test categorization**

## Base URL

{"Default base URL: `" + base_url + "`" if base_url else "Set your base URL in `pytest.ini` or use `--base-url` option"}

## Reports

Screenshots and reports are saved in the `reports/` folder.
'''
    
    def _generate_helpers(self) -> str:
        """Generate helper utilities."""
        return '''"""
Helper Utilities
Common utility functions for tests.
"""

import os
import json
from typing import Any, Dict, Optional
from datetime import datetime


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """
    Get environment variable.
    
    Args:
        key: Environment variable name
        default: Default value if not found
        
    Returns:
        Environment variable value
    """
    return os.environ.get(key, default)


def load_json_data(filepath: str) -> Dict[str, Any]:
    """
    Load JSON test data.
    
    Args:
        filepath: Path to JSON file
        
    Returns:
        Parsed JSON data
    """
    with open(filepath, 'r') as f:
        return json.load(f)


def generate_timestamp() -> str:
    """Generate timestamp string for unique naming."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def generate_unique_email(prefix: str = "test") -> str:
    """
    Generate unique email for testing.
    
    Args:
        prefix: Email prefix
        
    Returns:
        Unique email address
    """
    timestamp = generate_timestamp()
    return f"{prefix}_{timestamp}@test.com"


class WaitHelper:
    """Helper class for custom waits."""
    
    @staticmethod
    def wait_for_network_idle(page, timeout: int = 30000):
        """Wait for network to be idle."""
        page.wait_for_load_state("networkidle", timeout=timeout)
    
    @staticmethod
    def wait_for_url_change(page, initial_url: str, timeout: int = 30000):
        """Wait for URL to change from initial."""
        page.wait_for_function(
            f"() => window.location.href !== '{initial_url}'",
            timeout=timeout
        )
'''
