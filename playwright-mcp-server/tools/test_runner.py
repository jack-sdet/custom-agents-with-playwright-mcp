"""
Test Runner - Executes and validates tests
Runs tests using pytest and handles locator fixing.
"""

import subprocess
import re
import os
from typing import Any, Dict, List
from pathlib import Path


class TestRunner:
    """Runs tests and validates them."""
    
    def __init__(self):
        """Initialize test runner."""
        # Will use the test file's directory as the project root
        self.test_project_root = None
    
    async def run_test(self, test_file: str) -> Dict[str, Any]:
        """
        Run a test file using pytest.
        
        Args:
            test_file: Absolute path to test file
            
        Returns:
            Test execution results
        """
        try:
            # Use absolute path directly
            test_path = Path(test_file)
            
            if not test_path.exists():
                return {
                    "status": "Test file not found",
                    "path": str(test_path),
                    "success": False
                }
            
            # Derive project root from test file path (go up from tests folder)
            # Expect structure: project_root/tests/test_file.py
            project_root = test_path.parent.parent
            if test_path.parent.name == "tests":
                project_root = test_path.parent.parent
            else:
                project_root = test_path.parent
            
            # Run pytest
            result = subprocess.run(
                ["pytest", str(test_path), "-v", "--tb=short"],
                cwd=str(project_root),
                capture_output=True,
                text=True,
                timeout=60
            )
            
            # Parse output
            passed = "passed" in result.stdout.lower()
            failed = "failed" in result.stdout.lower()
            
            # Check for locator errors
            locator_errors = self._detect_locator_errors(result.stdout + result.stderr)
            
            return {
                "status": "Test executed",
                "passed": passed,
                "failed": failed,
                "has_locator_errors": len(locator_errors) > 0,
                "locator_errors": locator_errors,
                "output": result.stdout,
                "errors": result.stderr,
                "exit_code": result.returncode,
                "success": True
            }
            
        except subprocess.TimeoutExpired:
            return {
                "status": "Test execution timeout",
                "success": False,
                "error": "Test took longer than 60 seconds"
            }
        except Exception as e:
            return {
                "status": "Test execution failed",
                "error": str(e),
                "success": False
            }
    
    def _detect_locator_errors(self, output: str) -> List[Dict[str, str]]:
        """
        Detect locator-related errors from test output.
        
        Args:
            output: Test output text
            
        Returns:
            List of detected locator errors
        """
        errors = []
        
        # Common Playwright locator error patterns
        patterns = [
            r"Error: locator\('([^']+)'\).*not found",
            r"TimeoutError:.*waiting for locator\('([^']+)'\)",
            r"Error: Element.*'([^']+)'.*not found",
            r"strict mode violation.*'([^']+)'",
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, output, re.IGNORECASE)
            for match in matches:
                errors.append({
                    "locator": match.group(1),
                    "type": "not_found" if "not found" in match.group(0).lower() else "timeout"
                })
        
        return errors
    
    async def fix_locators(
        self,
        test_file: str,
        page_object_file: str,
        url: str,
        browser_tools: Any,
        element_inspector: Any
    ) -> Dict[str, Any]:
        """
        Fix broken locators by re-inspecting the page.
        
        Args:
            test_file: Path to test file
            page_object_file: Path to page object file
            url: URL to re-inspect
            browser_tools: Browser tools instance
            element_inspector: Element inspector instance
            
        Returns:
            Fix status
        """
        try:
            # Run test first to identify errors
            test_result = await self.run_test(test_file)
            
            if not test_result.get("has_locator_errors"):
                return {
                    "status": "No locator errors detected",
                    "test_passed": test_result.get("passed", False),
                    "success": True
                }
            
            # Get broken locators
            broken_locators = test_result.get("locator_errors", [])
            
            # Navigate to page
            if not browser_tools.state["browser"]:
                await browser_tools.launch()
            await browser_tools.navigate(url)
            
            # Re-inspect page to find new locators
            # Extract purpose from broken locators
            purposes = [self._extract_purpose_from_locator(loc["locator"]) for loc in broken_locators]
            
            new_locators = {}
            for purpose in purposes:
                inspection = await element_inspector.inspect(purpose)
                if inspection.get("success") and inspection.get("elements"):
                    # Get best match
                    best_element = inspection["elements"][0]
                    new_locators[purpose] = best_element.get("locator", {})
            
            # Update page object file
            if new_locators:
                self._update_page_object(page_object_file, new_locators)
            
            # Re-run test
            retest_result = await self.run_test(test_file)
            
            return {
                "status": "Locator fix attempted",
                "broken_locators": broken_locators,
                "new_locators": new_locators,
                "test_passed_after_fix": retest_result.get("passed", False),
                "retest_output": retest_result.get("output", ""),
                "success": True
            }
            
        except Exception as e:
            return {
                "status": "Locator fix failed",
                "error": str(e),
                "success": False
            }
    
    def _extract_purpose_from_locator(self, locator: str) -> str:
        """Extract purpose/intent from a locator string."""
        # Remove CSS/XPath syntax
        clean = re.sub(r'[#.\[\]\'\"=]', ' ', locator)
        # Get meaningful words
        words = [w for w in clean.split() if len(w) > 2]
        return ' '.join(words[:3]) if words else 'element'
    
    def _update_page_object(self, page_object_file: str, new_locators: Dict[str, Dict[str, str]]):
        """
        Update page object file with new locators.
        
        Args:
            page_object_file: Path to page object file
            new_locators: Dictionary of new locators to update
        """
        try:
            page_path = Path(page_object_file)
            if not page_path.exists():
                return
            
            content = page_path.read_text(encoding='utf-8')
            
            # Update locators in the file
            for purpose, locator in new_locators.items():
                # Find and replace locator definitions
                purpose_clean = purpose.lower().replace(' ', '_')
                pattern = rf"(self\.{purpose_clean}_locator\s*=\s*['\"])([^'\"]+)(['\"])"
                replacement = rf"\1{locator.get('playwright', '')}\3"
                content = re.sub(pattern, replacement, content)
            
            # Write back
            page_path.write_text(content, encoding='utf-8')
            
        except Exception as e:
            print(f"Error updating page object: {e}")
