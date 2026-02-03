"""
Test Generator - Creates test files and page objects
Generates complete Page Object Model tests based on inspected elements.
"""

import os
from typing import Any, Dict, List, Optional
from pathlib import Path


class TestGenerator:
    """Generates test files and page object classes."""
    
    def __init__(self):
        """Initialize test generator."""
        # Default path - can be overridden
        self.test_project_root = None
        self.tests_dir = None
        self.pages_dir = None
    
    def _setup_paths(self, output_path: Optional[str] = None):
        """Setup output paths."""
        if output_path:
            self.test_project_root = Path(output_path)
        else:
            # Default to current working directory
            self.test_project_root = Path.cwd()
        
        self.tests_dir = self.test_project_root / "tests"
        self.pages_dir = self.test_project_root / "pages"
    
    async def create_test(
        self,
        test_name: str,
        url: str,
        steps: List[str],
        browser_tools: Any,
        element_inspector: Any,
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a complete test with page object.
        
        Args:
            test_name: Name of the test (e.g., 'login', 'checkout')
            url: URL to test
            steps: List of test steps
            browser_tools: Browser tools instance
            element_inspector: Element inspector instance
            output_path: Directory to save test files (optional)
            
        Returns:
            Generation status with file paths
        """
        try:
            # Setup paths
            self._setup_paths(output_path)
            
            # Ensure directories exist
            self.tests_dir.mkdir(parents=True, exist_ok=True)
            self.pages_dir.mkdir(parents=True, exist_ok=True)
            
            # Initialize __init__.py files
            (self.tests_dir / "__init__.py").touch(exist_ok=True)
            (self.pages_dir / "__init__.py").touch(exist_ok=True)
            
            # File paths
            test_file = self.tests_dir / f"test_{test_name}.py"
            page_file = self.pages_dir / f"{test_name}_page.py"
            
            # Check if files already exist
            if test_file.exists():
                return {
                    "status": "Test already exists",
                    "test_file": str(test_file),
                    "page_file": str(page_file),
                    "success": False,
                    "message": "Test file already exists. Use a different name or delete the existing file."
                }
            
            # Launch browser if not already launched
            if not browser_tools.state["browser"]:
                await browser_tools.launch()
            
            # Navigate to URL
            await browser_tools.navigate(url)
            
            # Inspect page to find elements for all steps
            elements_by_step = {}
            for step in steps:
                inspection = await element_inspector.inspect(step)
                if inspection.get("success"):
                    elements_by_step[step] = inspection.get("elements", [])
            
            # Generate page object
            page_object_code = self._generate_page_object(test_name, url, elements_by_step)
            
            # Generate test file
            test_code = self._generate_test_file(test_name, steps, elements_by_step)
            
            # Write files
            page_file.write_text(page_object_code, encoding='utf-8')
            test_file.write_text(test_code, encoding='utf-8')
            
            return {
                "status": "Test created successfully",
                "test_file": str(test_file),
                "page_file": str(page_file),
                "steps": steps,
                "elements_found": {step: len(elems) for step, elems in elements_by_step.items()},
                "success": True
            }
            
        except Exception as e:
            return {
                "status": "Test creation failed",
                "error": str(e),
                "success": False
            }
    
    def _generate_page_object(
        self,
        test_name: str,
        url: str,
        elements_by_step: Dict[str, List[Dict[str, Any]]]
    ) -> str:
        """Generate page object class code."""
        class_name = ''.join(word.capitalize() for word in test_name.split('_')) + 'Page'
        
        # Collect all unique locators
        locators = {}
        for step, elements in elements_by_step.items():
            if elements:
                for i, elem_data in enumerate(elements[:3]):  # Top 3 elements per step
                    locator = elem_data.get('locator', {})
                    element_info = elem_data.get('element', {})
                    
                    # Create locator name
                    step_clean = step.lower().replace(' ', '_')
                    locator_name = f"{step_clean}_{i}" if i > 0 else step_clean
                    
                    locators[locator_name] = {
                        'value': locator.get('playwright', ''),
                        'description': elem_data.get('description', ''),
                        'strategy': locator.get('strategy', 'css')
                    }
        
        code = f'''"""
Page Object for {test_name.replace('_', ' ').title()}
Auto-generated by Playwright MCP Server
"""

from playwright.sync_api import Page, expect


class {class_name}:
    """Page object for {url}"""
    
    def __init__(self, page: Page):
        """
        Initialize page object.
        
        Args:
            page: Playwright page instance
        """
        self.page = page
        self.url = "{url}"
'''
        
        # Add locators as class properties
        code += "\n        # Locators\n"
        for name, locator in locators.items():
            code += f"        self.{name}_locator = '{locator['value']}'  # {locator['description']}\n"
        
        # Add navigation method
        code += f'''
    
    def navigate(self):
        """Navigate to the page."""
        self.page.goto(self.url)
'''
        
        # Add interaction methods based on steps
        for step, elements in elements_by_step.items():
            if elements:
                method_name = step.lower().replace(' ', '_').replace('-', '_')
                top_element = elements[0]
                locator = top_element.get('locator', {})
                element_info = top_element.get('element', {})
                
                # Determine method type based on element
                if element_info.get('tagName') in ['input', 'textarea']:
                    if element_info.get('type') == 'password':
                        code += f'''
    def {method_name}(self, password: str):
        """Fill password field: {top_element.get('description', '')}"""
        self.page.fill('{locator.get('playwright', '')}', password)
'''
                    else:
                        code += f'''
    def {method_name}(self, text: str):
        """Fill field: {top_element.get('description', '')}"""
        self.page.fill('{locator.get('playwright', '')}', text)
'''
                elif element_info.get('tagName') in ['button', 'a'] or 'click' in step.lower():
                    code += f'''
    def {method_name}(self):
        """Click: {top_element.get('description', '')}"""
        self.page.click('{locator.get('playwright', '')}')
'''
                else:
                    code += f'''
    def {method_name}(self):
        """Interact with: {top_element.get('description', '')}"""
        self.page.click('{locator.get('playwright', '')}')
'''
        
        return code
    
    def _generate_test_file(
        self,
        test_name: str,
        steps: List[str],
        elements_by_step: Dict[str, List[Dict[str, Any]]]
    ) -> str:
        """Generate test file code."""
        class_name = ''.join(word.capitalize() for word in test_name.split('_')) + 'Page'
        
        code = f'''"""
Test for {test_name.replace('_', ' ').title()}
Auto-generated by Playwright MCP Server
"""

import pytest
from playwright.sync_api import Page, expect
from pages.{test_name}_page import {class_name}


def test_{test_name}(page: Page):
    """Test {test_name.replace('_', ' ')} functionality."""
    # Initialize page object
    {test_name}_page = {class_name}(page)
    
    # Navigate to page
    {test_name}_page.navigate()
    
    # Test steps
'''
        
        # Add test steps as method calls
        for i, step in enumerate(steps, 1):
            method_name = step.lower().replace(' ', '_').replace('-', '_')
            
            # Try to determine if this is a fill or click action
            if elements_by_step.get(step):
                element = elements_by_step[step][0].get('element', {})
                
                if element.get('tagName') in ['input', 'textarea']:
                    if element.get('type') == 'password':
                        code += f"    {test_name}_page.{method_name}('TestPassword123')\n"
                    else:
                        placeholder = element.get('placeholder', 'test value')
                        code += f"    {test_name}_page.{method_name}('test_{method_name}')\n"
                else:
                    code += f"    {test_name}_page.{method_name}()\n"
            else:
                code += f"    # TODO: Implement step: {step}\n"
            
            code += f"    page.wait_for_timeout(1000)  # Wait for step {i} to complete\n\n"
        
        # Add basic assertion
        code += '''    # Verify test completed
    # TODO: Add specific assertions based on expected outcome
    assert page.url is not None
'''
        
        return code
