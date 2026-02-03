"""
Browser Tools - Basic Playwright operations
Provides low-level browser automation capabilities.
"""

from typing import Any, Dict, Optional
from playwright.async_api import async_playwright, Browser, Page, BrowserContext


class BrowserTools:
    """Handles basic browser operations using Playwright."""
    
    def __init__(self, browser_state: Dict[str, Any]):
        """
        Initialize browser tools.
        
        Args:
            browser_state: Shared browser state dictionary
        """
        self.state = browser_state
    
    async def launch(self, browser_type: str = "chromium", headless: bool = False) -> Dict[str, Any]:
        """
        Launch a new browser instance.
        
        Args:
            browser_type: Type of browser (chromium, firefox, webkit)
            headless: Whether to run in headless mode
            
        Returns:
            Status message
        """
        try:
            if self.state["browser"]:
                return {"status": "Browser already running", "success": True}
            
            # Initialize Playwright
            self.state["playwright"] = await async_playwright().start()
            
            # Launch browser
            browser_launcher = getattr(self.state["playwright"], browser_type)
            self.state["browser"] = await browser_launcher.launch(headless=headless)
            
            # Create context and page
            self.state["context"] = await self.state["browser"].new_context()
            self.state["page"] = await self.state["context"].new_page()
            
            return {
                "status": "Browser launched successfully",
                "browser_type": browser_type,
                "headless": headless,
                "success": True
            }
        except Exception as e:
            return {"status": "Failed to launch browser", "error": str(e), "success": False}
    
    async def navigate(self, url: str) -> Dict[str, Any]:
        """
        Navigate to a URL.
        
        Args:
            url: URL to navigate to
            
        Returns:
            Navigation status
        """
        try:
            if not self.state["page"]:
                return {"status": "Browser not launched", "success": False}
            
            await self.state["page"].goto(url, wait_until="domcontentloaded")
            title = await self.state["page"].title()
            
            return {
                "status": "Navigation successful",
                "url": url,
                "title": title,
                "success": True
            }
        except Exception as e:
            return {"status": "Navigation failed", "error": str(e), "success": False}
    
    async def click(self, selector: str) -> Dict[str, Any]:
        """
        Click an element on the page.
        
        Args:
            selector: CSS selector or text to click
            
        Returns:
            Click status
        """
        try:
            if not self.state["page"]:
                return {"status": "Browser not launched", "success": False}
            
            await self.state["page"].click(selector)
            
            return {
                "status": "Click successful",
                "selector": selector,
                "success": True
            }
        except Exception as e:
            return {"status": "Click failed", "error": str(e), "success": False}
    
    async def fill(self, selector: str, value: str) -> Dict[str, Any]:
        """
        Fill an input field.
        
        Args:
            selector: CSS selector for input field
            value: Value to fill
            
        Returns:
            Fill status
        """
        try:
            if not self.state["page"]:
                return {"status": "Browser not launched", "success": False}
            
            await self.state["page"].fill(selector, value)
            
            return {
                "status": "Fill successful",
                "selector": selector,
                "success": True
            }
        except Exception as e:
            return {"status": "Fill failed", "error": str(e), "success": False}
    
    async def screenshot(self, path: str) -> Dict[str, Any]:
        """
        Take a screenshot of the current page.
        
        Args:
            path: Path to save screenshot
            
        Returns:
            Screenshot status
        """
        try:
            if not self.state["page"]:
                return {"status": "Browser not launched", "success": False}
            
            await self.state["page"].screenshot(path=path)
            
            return {
                "status": "Screenshot saved",
                "path": path,
                "success": True
            }
        except Exception as e:
            return {"status": "Screenshot failed", "error": str(e), "success": False}
    
    async def close(self) -> Dict[str, Any]:
        """
        Close the browser instance.
        
        Returns:
            Close status
        """
        try:
            if self.state["browser"]:
                await self.state["browser"].close()
                self.state["browser"] = None
                self.state["page"] = None
                self.state["context"] = None
            
            if self.state["playwright"]:
                await self.state["playwright"].stop()
                self.state["playwright"] = None
            
            return {
                "status": "Browser closed successfully",
                "success": True
            }
        except Exception as e:
            return {"status": "Failed to close browser", "error": str(e), "success": False}
    
    async def get_page_content(self) -> Optional[str]:
        """Get current page HTML content."""
        if not self.state["page"]:
            return None
        return await self.state["page"].content()
    
    async def evaluate(self, script: str) -> Any:
        """Execute JavaScript on the page."""
        if not self.state["page"]:
            return None
        return await self.state["page"].evaluate(script)
