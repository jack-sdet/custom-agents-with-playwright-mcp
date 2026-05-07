"""
Element Inspector - Smart element detection and analysis
Uses heuristics and semantic analysis to find elements on a page.
"""

import re
from typing import Any, Dict, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from tools.browser_tools import BrowserSessionManager

DEFAULT_SESSION = "default"


class ElementInspector:
    """Intelligently inspects page elements and suggests locators."""
    
    def __init__(self, session_manager: "BrowserSessionManager"):
        self.session_manager = session_manager
        # Legacy accessor – points to the *default* session dict.
        self.state = session_manager.get(DEFAULT_SESSION)
    
    def _page(self, session_id: Optional[str] = None):
        return self.session_manager.get(session_id or DEFAULT_SESSION)["page"]
    
    async def inspect(self, purpose: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Inspect page and identify elements for a given purpose."""
        try:
            page = self._page(session_id)
            if not page:
                return {"status": "Browser not launched", "success": False}
            
            elements = await self._extract_elements(session_id=session_id)
            relevant_elements = self._match_elements_to_purpose(elements, purpose)
            
            return {
                "status": "Inspection complete",
                "purpose": purpose,
                "elements": relevant_elements,
                "success": True
            }
        except Exception as e:
            return {"status": "Inspection failed", "error": str(e), "success": False}
    
    async def _extract_elements(self, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Extract all interactive elements from the page.
        
        Returns:
            List of element information dictionaries
        """
        script = """
        () => {
            const elements = [];
            
            // Get all interactive elements
            const selectors = [
                'input', 'button', 'a', 'select', 'textarea',
                '[role="button"]', '[onclick]', '[type="submit"]'
            ];
            
            selectors.forEach(selector => {
                document.querySelectorAll(selector).forEach((el, idx) => {
                    const rect = el.getBoundingClientRect();
                    
                    // Only visible elements
                    if (rect.width > 0 && rect.height > 0) {
                        elements.push({
                            tagName: el.tagName.toLowerCase(),
                            type: el.type || '',
                            id: el.id || '',
                            name: el.name || '',
                            className: el.className || '',
                            text: el.innerText?.trim().substring(0, 100) || '',
                            placeholder: el.placeholder || '',
                            value: el.value || '',
                            ariaLabel: el.getAttribute('aria-label') || '',
                            dataTestId: el.getAttribute('data-testid') || el.getAttribute('data-test-id') || '',
                            href: el.href || '',
                            visible: true
                        });
                    }
                });
            });
            
            return elements;
        }
        """
        
        page = self._page(session_id)
        elements = await page.evaluate(script)
        return elements
    
    def _match_elements_to_purpose(self, elements: List[Dict[str, Any]], purpose: str) -> List[Dict[str, Any]]:
        """
        Match elements to the given purpose using heuristics.
        
        Args:
            elements: List of extracted elements
            purpose: What to look for
            
        Returns:
            List of relevant elements with suggested locators
        """
        purpose_lower = purpose.lower()
        matched = []
        
        # Define keyword patterns for common purposes
        patterns = {
            'login': ['login', 'sign in', 'signin', 'username', 'password', 'email'],
            'checkout': ['checkout', 'cart', 'purchase', 'buy', 'order'],
            'search': ['search', 'find', 'query'],
            'submit': ['submit', 'send', 'post', 'save'],
            'cart': ['cart', 'bag', 'basket', 'add to cart'],
            'form': ['input', 'field', 'form'],
            'navigation': ['nav', 'menu', 'link'],
        }
        
        # Determine relevant keywords
        keywords = []
        for category, words in patterns.items():
            if category in purpose_lower:
                keywords.extend(words)
        
        # If no specific pattern, use words from purpose
        if not keywords:
            keywords = purpose_lower.split()
        
        # Match elements
        for element in elements:
            score = self._calculate_relevance_score(element, keywords)
            
            if score > 0:
                # Generate best locator
                locator = self._generate_best_locator(element)
                
                matched.append({
                    "element": element,
                    "locator": locator,
                    "score": score,
                    "description": self._describe_element(element)
                })
        
        # Sort by relevance score
        matched.sort(key=lambda x: x["score"], reverse=True)
        
        return matched[:10]  # Return top 10 matches
    
    def _calculate_relevance_score(self, element: Dict[str, Any], keywords: List[str]) -> int:
        """Calculate relevance score for an element based on keywords."""
        score = 0
        
        # Check all text fields
        searchable_fields = [
            element.get('text', ''),
            element.get('id', ''),
            element.get('name', ''),
            element.get('placeholder', ''),
            element.get('ariaLabel', ''),
            element.get('dataTestId', ''),
        ]
        
        searchable_text = ' '.join(searchable_fields).lower()
        
        for keyword in keywords:
            if keyword in searchable_text:
                score += 10
        
        # Bonus for having test IDs
        if element.get('dataTestId'):
            score += 5
        
        # Bonus for having ID
        if element.get('id'):
            score += 3
        
        return score
    
    def _generate_best_locator(self, element: Dict[str, Any]) -> Dict[str, str]:
        """
        Generate the best locator strategy for an element.
        
        Args:
            element: Element information
            
        Returns:
            Dictionary with locator strategy and value
        """
        # Priority: data-testid > id > name > text > css
        
        if element.get('dataTestId'):
            return {
                "strategy": "data-testid",
                "value": element['dataTestId'],
                "playwright": f"[data-testid='{element['dataTestId']}']"
            }
        
        if element.get('id'):
            return {
                "strategy": "id",
                "value": element['id'],
                "playwright": f"#{element['id']}"
            }
        
        if element.get('name'):
            return {
                "strategy": "name",
                "value": element['name'],
                "playwright": f"[name='{element['name']}']"
            }
        
        if element.get('text') and len(element['text']) < 50:
            return {
                "strategy": "text",
                "value": element['text'],
                "playwright": f"text={element['text']}"
            }
        
        # Fallback to CSS selector
        css = element['tagName']
        if element.get('type'):
            css += f"[type='{element['type']}']"
        if element.get('className'):
            classes = element['className'].split()[:2]  # Use first 2 classes
            css += '.' + '.'.join(classes)
        
        return {
            "strategy": "css",
            "value": css,
            "playwright": css
        }
    
    def _describe_element(self, element: Dict[str, Any]) -> str:
        """Generate a human-readable description of an element."""
        parts = [element['tagName']]
        
        if element.get('type'):
            parts.append(f"type={element['type']}")
        
        if element.get('text'):
            parts.append(f"text='{element['text'][:30]}'")
        
        if element.get('placeholder'):
            parts.append(f"placeholder='{element['placeholder']}'")
        
        return ' '.join(parts)
