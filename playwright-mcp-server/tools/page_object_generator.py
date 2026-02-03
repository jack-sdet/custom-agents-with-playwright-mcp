"""
Page Object Generator - Creates Page Object classes from inspected elements
Generates complete, ready-to-use page objects for teams.
"""

import re
from typing import Any, Dict, List, Optional
from pathlib import Path


class PageObjectGenerator:
    """Generates Page Object Model classes from page elements."""
    
    def __init__(self, browser_state: Dict[str, Any]):
        """
        Initialize page object generator.
        
        Args:
            browser_state: Shared browser state dictionary
        """
        self.state = browser_state
    
    async def generate_page_object(
        self,
        page_name: str,
        output_path: str,
        url: Optional[str] = None,
        include_methods: bool = True
    ) -> Dict[str, Any]:
        """
        Generate a complete Page Object class from the current page.
        
        Args:
            page_name: Name for the page object (e.g., 'login', 'checkout')
            output_path: Directory to save the page object file
            url: Optional URL to navigate to first
            include_methods: Whether to generate interaction methods
            
        Returns:
            Generation result with file path and elements found
        """
        try:
            if not self.state["page"]:
                return {
                    "status": "Browser not launched. Use browser_launch first.",
                    "success": False
                }
            
            # Navigate if URL provided
            if url:
                await self.state["page"].goto(url, wait_until="domcontentloaded")
            
            # Extract all interactive elements
            elements = await self._extract_all_elements()
            
            # Categorize elements
            categorized = self._categorize_elements(elements)
            
            # Generate the page object code
            code = self._generate_page_object_code(page_name, categorized, include_methods)
            
            # Write to file
            output_dir = Path(output_path)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            file_name = f"{self._to_snake_case(page_name)}_page.py"
            file_path = output_dir / file_name
            file_path.write_text(code, encoding='utf-8')
            
            # Create __init__.py if not exists
            init_file = output_dir / "__init__.py"
            if not init_file.exists():
                init_file.touch()
            
            return {
                "status": "Page object generated successfully",
                "file_path": str(file_path),
                "page_name": page_name,
                "elements_found": {
                    "inputs": len(categorized.get("inputs", [])),
                    "buttons": len(categorized.get("buttons", [])),
                    "links": len(categorized.get("links", [])),
                    "selects": len(categorized.get("selects", [])),
                    "textareas": len(categorized.get("textareas", [])),
                    "forms": len(categorized.get("forms", [])),
                },
                "total_elements": sum(len(v) for v in categorized.values()),
                "success": True
            }
            
        except Exception as e:
            return {
                "status": "Page object generation failed",
                "error": str(e),
                "success": False
            }
    
    async def _extract_all_elements(self) -> List[Dict[str, Any]]:
        """Extract all interactive elements from the page."""
        script = """
        () => {
            const elements = [];
            
            // Interactive element selectors
            const selectors = [
                'input:not([type="hidden"])',
                'button',
                'a[href]',
                'select',
                'textarea',
                '[role="button"]',
                '[role="link"]',
                '[role="textbox"]',
                '[role="checkbox"]',
                '[role="radio"]',
                '[onclick]',
                '[type="submit"]',
                'form'
            ];
            
            const seen = new Set();
            
            selectors.forEach(selector => {
                document.querySelectorAll(selector).forEach(el => {
                    const rect = el.getBoundingClientRect();
                    
                    // Skip hidden/invisible elements
                    if (rect.width === 0 || rect.height === 0) return;
                    
                    // Create unique key to avoid duplicates
                    const key = el.outerHTML.substring(0, 200);
                    if (seen.has(key)) return;
                    seen.add(key);
                    
                    elements.push({
                        tagName: el.tagName.toLowerCase(),
                        type: el.type || el.getAttribute('type') || '',
                        id: el.id || '',
                        name: el.name || '',
                        className: typeof el.className === 'string' ? el.className : '',
                        text: (el.innerText || el.textContent || '').trim().substring(0, 50),
                        placeholder: el.placeholder || '',
                        ariaLabel: el.getAttribute('aria-label') || '',
                        dataTestId: el.getAttribute('data-testid') || 
                                   el.getAttribute('data-test-id') || 
                                   el.getAttribute('data-cy') || '',
                        href: el.href || '',
                        value: el.tagName === 'SELECT' ? '' : (el.value || ''),
                        role: el.getAttribute('role') || '',
                        for: el.getAttribute('for') || '',
                        action: el.action || '',
                        method: el.method || ''
                    });
                });
            });
            
            return elements;
        }
        """
        return await self.state["page"].evaluate(script)
    
    def _categorize_elements(self, elements: List[Dict[str, Any]]) -> Dict[str, List[Dict]]:
        """Categorize elements by type."""
        categorized = {
            "inputs": [],
            "buttons": [],
            "links": [],
            "selects": [],
            "textareas": [],
            "forms": [],
            "other": []
        }
        
        for el in elements:
            tag = el.get("tagName", "")
            role = el.get("role", "")
            el_type = el.get("type", "")
            
            # Generate best locator for this element
            el["locator"] = self._generate_locator(el)
            el["locator_name"] = self._generate_locator_name(el)
            
            if tag == "input":
                categorized["inputs"].append(el)
            elif tag == "button" or role == "button" or el_type == "submit":
                categorized["buttons"].append(el)
            elif tag == "a" or role == "link":
                categorized["links"].append(el)
            elif tag == "select":
                categorized["selects"].append(el)
            elif tag == "textarea" or role == "textbox":
                categorized["textareas"].append(el)
            elif tag == "form":
                categorized["forms"].append(el)
            else:
                categorized["other"].append(el)
        
        return categorized
    
    def _generate_locator(self, element: Dict[str, Any]) -> str:
        """Generate the best Playwright locator for an element."""
        # Priority order: data-testid > id > name > placeholder > text > css
        
        if element.get("dataTestId"):
            return f'[data-testid="{element["dataTestId"]}"]'
        
        if element.get("id"):
            return f'#{element["id"]}'
        
        if element.get("name"):
            return f'[name="{element["name"]}"]'
        
        if element.get("placeholder"):
            return f'[placeholder="{element["placeholder"]}"]'
        
        if element.get("ariaLabel"):
            return f'[aria-label="{element["ariaLabel"]}"]'
        
        # For buttons/links with text
        if element.get("text") and element.get("tagName") in ["button", "a"]:
            text = element["text"].replace('"', '\\"')
            return f'text="{text}"'
        
        # Fallback to tag + class
        tag = element.get("tagName", "div")
        if element.get("className"):
            first_class = element["className"].split()[0]
            return f'{tag}.{first_class}'
        
        return tag
    
    def _generate_locator_name(self, element: Dict[str, Any]) -> str:
        """Generate a descriptive name for the locator."""
        # Try to create meaningful name from element attributes
        name_parts = []
        
        el_type = element.get("type", "")
        tag = element.get("tagName", "")
        
        # Add type prefix
        if el_type == "password":
            name_parts.append("password")
        elif el_type == "email":
            name_parts.append("email")
        elif el_type == "submit":
            name_parts.append("submit")
        elif tag == "button":
            name_parts.append("btn")
        elif tag == "a":
            name_parts.append("link")
        elif tag == "input":
            name_parts.append("input")
        elif tag == "select":
            name_parts.append("select")
        elif tag == "textarea":
            name_parts.append("textarea")
        
        # Add identifier
        if element.get("id"):
            name_parts.append(self._to_snake_case(element["id"]))
        elif element.get("name"):
            name_parts.append(self._to_snake_case(element["name"]))
        elif element.get("placeholder"):
            name_parts.append(self._to_snake_case(element["placeholder"][:20]))
        elif element.get("ariaLabel"):
            name_parts.append(self._to_snake_case(element["ariaLabel"][:20]))
        elif element.get("text"):
            name_parts.append(self._to_snake_case(element["text"][:20]))
        
        name = "_".join(name_parts) if name_parts else "element"
        
        # Clean up the name
        name = re.sub(r'[^a-z0-9_]', '', name.lower())
        name = re.sub(r'_+', '_', name)
        name = name.strip('_')
        
        return name or "element"
    
    def _to_snake_case(self, text: str) -> str:
        """Convert text to snake_case."""
        # Handle camelCase
        text = re.sub(r'([a-z])([A-Z])', r'\1_\2', text)
        # Replace spaces and hyphens
        text = re.sub(r'[\s\-]+', '_', text)
        # Remove special characters
        text = re.sub(r'[^a-zA-Z0-9_]', '', text)
        return text.lower()
    
    def _to_pascal_case(self, text: str) -> str:
        """Convert text to PascalCase."""
        words = re.split(r'[\s_\-]+', text)
        return ''.join(word.capitalize() for word in words if word)
    
    def _generate_page_object_code(
        self,
        page_name: str,
        categorized: Dict[str, List[Dict]],
        include_methods: bool
    ) -> str:
        """Generate the complete Page Object class code."""
        class_name = self._to_pascal_case(page_name) + "Page"
        snake_name = self._to_snake_case(page_name)
        
        # Track used locator names to avoid duplicates
        used_names = set()
        
        code = f'''"""
{class_name} - Page Object Model
Auto-generated by Playwright MCP Server

This page object provides locators and methods for interacting with the page.
Modify locators as needed if they change.
"""

from playwright.sync_api import Page, expect
from pages.base_page import BasePage


class {class_name}(BasePage):
    """Page object for {page_name.replace('_', ' ').title()}."""
    
    # ==================== LOCATORS ====================
'''
        
        # Add locators for each category
        for category, elements in categorized.items():
            if not elements or category == "forms":
                continue
            
            code += f"\n    # {category.title()}\n"
            
            for el in elements[:15]:  # Limit to 15 per category
                locator_name = el.get("locator_name", "element")
                
                # Make unique if duplicate
                original_name = locator_name
                counter = 1
                while locator_name.upper() in used_names:
                    locator_name = f"{original_name}_{counter}"
                    counter += 1
                used_names.add(locator_name.upper())
                
                locator = el.get("locator", "")
                comment = ""
                if el.get("text"):
                    comment = f"  # {el['text'][:30]}"
                elif el.get("placeholder"):
                    comment = f"  # {el['placeholder'][:30]}"
                
                code += f'    {locator_name.upper()} = "{locator}"{comment}\n'
        
        # Constructor
        code += f'''
    # ==================== CONSTRUCTOR ====================
    
    def __init__(self, page: Page):
        """Initialize {class_name}."""
        super().__init__(page)
        self.path = "/"  # Update with actual path
'''
        
        if include_methods:
            code += self._generate_methods(categorized, used_names)
        
        return code
    
    def _generate_methods(self, categorized: Dict[str, List[Dict]], used_names: set) -> str:
        """Generate interaction methods for the page object."""
        code = '''
    # ==================== ACTIONS ====================
'''
        
        # Generate fill methods for inputs
        for el in categorized.get("inputs", [])[:10]:
            name = el.get("locator_name", "input")
            method_name = f"enter_{name}".replace("input_", "")
            locator_const = name.upper()
            
            if locator_const in used_names:
                input_type = el.get("type", "text")
                if input_type == "password":
                    code += f'''
    def {method_name}(self, password: str):
        """Enter password."""
        self.fill(self.{locator_const}, password)
'''
                else:
                    code += f'''
    def {method_name}(self, text: str):
        """Enter text in {name.replace('_', ' ')} field."""
        self.fill(self.{locator_const}, text)
'''
        
        # Generate click methods for buttons
        for el in categorized.get("buttons", [])[:10]:
            name = el.get("locator_name", "button")
            method_name = f"click_{name}".replace("btn_", "")
            locator_const = name.upper()
            
            if locator_const in used_names:
                text = el.get("text", name)[:30]
                code += f'''
    def {method_name}(self):
        """Click {text} button."""
        self.click(self.{locator_const})
'''
        
        # Generate click methods for links
        for el in categorized.get("links", [])[:5]:
            name = el.get("locator_name", "link")
            method_name = f"click_{name}".replace("link_", "")
            locator_const = name.upper()
            
            if locator_const in used_names:
                text = el.get("text", name)[:30]
                code += f'''
    def {method_name}(self):
        """Click {text} link."""
        self.click(self.{locator_const})
'''
        
        # Generate select methods
        for el in categorized.get("selects", [])[:5]:
            name = el.get("locator_name", "select")
            method_name = f"select_{name}".replace("select_", "")
            locator_const = name.upper()
            
            if locator_const in used_names:
                code += f'''
    def {method_name}(self, value: str):
        """Select option from {name.replace('_', ' ')}."""
        self.page.select_option(self.{locator_const}, value)
'''
        
        code += '''
    # ==================== VERIFICATIONS ====================
    
    def verify_page_loaded(self):
        """Verify the page is loaded correctly."""
        self.wait_for_page_load()
        # Add specific element checks here
'''
        
        return code


class LocatorValidator:
    """Validates locators work on the current page."""
    
    def __init__(self, browser_state: Dict[str, Any]):
        """Initialize locator validator."""
        self.state = browser_state
    
    async def validate_locators(
        self,
        locators: List[str],
        url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validate a list of locators against the current page.
        
        Args:
            locators: List of locator strings to validate
            url: Optional URL to navigate to first
            
        Returns:
            Validation results for each locator
        """
        try:
            if not self.state["page"]:
                return {
                    "status": "Browser not launched",
                    "success": False
                }
            
            if url:
                await self.state["page"].goto(url, wait_until="domcontentloaded")
            
            results = []
            passed = 0
            failed = 0
            
            for locator in locators:
                try:
                    # Try to find the element
                    element = self.state["page"].locator(locator)
                    count = await element.count()
                    
                    if count == 0:
                        results.append({
                            "locator": locator,
                            "status": "not_found",
                            "count": 0,
                            "valid": False
                        })
                        failed += 1
                    elif count == 1:
                        # Check visibility
                        is_visible = await element.is_visible()
                        results.append({
                            "locator": locator,
                            "status": "found" if is_visible else "hidden",
                            "count": 1,
                            "visible": is_visible,
                            "valid": True
                        })
                        passed += 1
                    else:
                        results.append({
                            "locator": locator,
                            "status": "multiple_matches",
                            "count": count,
                            "valid": False,
                            "warning": f"Locator matches {count} elements. Consider being more specific."
                        })
                        failed += 1
                        
                except Exception as e:
                    results.append({
                        "locator": locator,
                        "status": "error",
                        "error": str(e),
                        "valid": False
                    })
                    failed += 1
            
            return {
                "status": "Validation complete",
                "total": len(locators),
                "passed": passed,
                "failed": failed,
                "results": results,
                "success": True
            }
            
        except Exception as e:
            return {
                "status": "Validation failed",
                "error": str(e),
                "success": False
            }
    
    async def suggest_fix(self, broken_locator: str) -> Dict[str, Any]:
        """
        Suggest a fix for a broken locator.
        
        Args:
            broken_locator: The locator that isn't working
            
        Returns:
            Suggested alternative locators
        """
        try:
            if not self.state["page"]:
                return {"status": "Browser not launched", "success": False}
            
            # Extract elements and find similar ones
            script = """
            (brokenLocator) => {
                const suggestions = [];
                
                // Try to understand what the locator was looking for
                let searchTerms = [];
                
                // Extract ID if present
                const idMatch = brokenLocator.match(/#([a-zA-Z0-9_-]+)/);
                if (idMatch) searchTerms.push(idMatch[1]);
                
                // Extract class if present
                const classMatch = brokenLocator.match(/\\.([a-zA-Z0-9_-]+)/);
                if (classMatch) searchTerms.push(classMatch[1]);
                
                // Extract name if present
                const nameMatch = brokenLocator.match(/\\[name="([^"]+)"\\]/);
                if (nameMatch) searchTerms.push(nameMatch[1]);
                
                // Search for elements with similar attributes
                const allElements = document.querySelectorAll('input, button, a, select, textarea, [role]');
                
                allElements.forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) return;
                    
                    const attrs = [el.id, el.name, el.className, el.placeholder, el.getAttribute('aria-label')];
                    const attrStr = attrs.join(' ').toLowerCase();
                    
                    for (const term of searchTerms) {
                        if (attrStr.includes(term.toLowerCase())) {
                            suggestions.push({
                                id: el.id,
                                name: el.name,
                                className: el.className,
                                placeholder: el.placeholder,
                                dataTestId: el.getAttribute('data-testid'),
                                tag: el.tagName.toLowerCase()
                            });
                            break;
                        }
                    }
                });
                
                return suggestions.slice(0, 5);
            }
            """
            
            similar = await self.state["page"].evaluate(script, broken_locator)
            
            alternatives = []
            for el in similar:
                if el.get("dataTestId"):
                    alternatives.append(f'[data-testid="{el["dataTestId"]}"]')
                if el.get("id"):
                    alternatives.append(f'#{el["id"]}')
                if el.get("name"):
                    alternatives.append(f'[name="{el["name"]}"]')
            
            return {
                "status": "Suggestions generated",
                "broken_locator": broken_locator,
                "similar_elements": similar,
                "suggested_alternatives": list(set(alternatives)),
                "success": True
            }
            
        except Exception as e:
            return {
                "status": "Suggestion failed",
                "error": str(e),
                "success": False
            }
