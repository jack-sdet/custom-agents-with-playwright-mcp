"""
Browser Tools - Basic Playwright operations
Provides low-level browser automation capabilities.
Supports multiple concurrent browser sessions keyed by `session_id`.
"""

from typing import Any, Dict, Optional
from playwright.async_api import async_playwright, Browser, Page, BrowserContext

# Default session used when no session_id is supplied (backward-compatible).
DEFAULT_SESSION = "default"


def _empty_session() -> Dict[str, Any]:
    """Return a fresh, empty session state dict."""
    return {
        "playwright": None,
        "browser": None,
        "page": None,
        "context": None,
    }


class BrowserSessionManager:
    """Manages multiple independent browser sessions."""

    def __init__(self):
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def get(self, session_id: str = DEFAULT_SESSION) -> Dict[str, Any]:
        """Return the state dict for *session_id*, creating it lazily."""
        if session_id not in self._sessions:
            self._sessions[session_id] = _empty_session()
        return self._sessions[session_id]

    def remove(self, session_id: str = DEFAULT_SESSION) -> None:
        """Drop a session after it has been closed."""
        self._sessions.pop(session_id, None)

    def list_sessions(self) -> list[str]:
        """Return all active session ids."""
        return [sid for sid, s in self._sessions.items() if s.get("browser") is not None]


class BrowserTools:
    """Handles basic browser operations using Playwright.

    Each call optionally accepts a ``session_id`` so that multiple
    browser instances can coexist (e.g. parallel heals).  When omitted
    the ``"default"`` session is used, keeping full backward
    compatibility.
    """

    def __init__(self, session_manager: "BrowserSessionManager"):
        self.session_manager = session_manager
        # Legacy accessor so existing code that reads `browser_tools.state`
        # keeps working (points to the *default* session).
        self.state = session_manager.get(DEFAULT_SESSION)

    # ---- helpers ----
    def _s(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        return self.session_manager.get(session_id or DEFAULT_SESSION)
    
    async def launch(self, browser_type: str = "chromium", headless: bool = False, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Launch a new browser instance.
        
        Args:
            browser_type: Type of browser (chromium, firefox, webkit)
            headless: Whether to run in headless mode
            session_id: Optional session key for multi-instance support
            
        Returns:
            Status message
        """
        try:
            state = self._s(session_id)
            sid = session_id or DEFAULT_SESSION

            if state["browser"]:
                return {"status": "Browser already running", "session_id": sid, "success": True}
            
            # Initialize Playwright
            state["playwright"] = await async_playwright().start()
            
            # Launch browser
            browser_launcher = getattr(state["playwright"], browser_type)
            state["browser"] = await browser_launcher.launch(headless=headless)
            
            # Create context and page
            state["context"] = await state["browser"].new_context()
            state["page"] = await state["context"].new_page()
            
            return {
                "status": "Browser launched successfully",
                "browser_type": browser_type,
                "headless": headless,
                "session_id": sid,
                "success": True
            }
        except Exception as e:
            return {"status": "Failed to launch browser", "error": str(e), "success": False}
    
    async def navigate(self, url: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Navigate to a URL."""
        try:
            state = self._s(session_id)
            if not state["page"]:
                return {"status": "Browser not launched", "success": False}
            
            await state["page"].goto(url, wait_until="domcontentloaded")
            title = await state["page"].title()
            
            return {
                "status": "Navigation successful",
                "url": url,
                "title": title,
                "success": True
            }
        except Exception as e:
            return {"status": "Navigation failed", "error": str(e), "success": False}
    
    async def click(self, selector: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Click an element on the page."""
        try:
            state = self._s(session_id)
            if not state["page"]:
                return {"status": "Browser not launched", "success": False}
            
            await state["page"].click(selector)
            
            return {
                "status": "Click successful",
                "selector": selector,
                "success": True
            }
        except Exception as e:
            return {"status": "Click failed", "error": str(e), "success": False}
    
    async def fill(self, selector: str, value: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Fill an input field."""
        try:
            state = self._s(session_id)
            if not state["page"]:
                return {"status": "Browser not launched", "success": False}
            
            await state["page"].fill(selector, value)
            
            return {
                "status": "Fill successful",
                "selector": selector,
                "success": True
            }
        except Exception as e:
            return {"status": "Fill failed", "error": str(e), "success": False}
    
    async def screenshot(self, path: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Take a screenshot of the current page."""
        try:
            state = self._s(session_id)
            if not state["page"]:
                return {"status": "Browser not launched", "success": False}
            
            await state["page"].screenshot(path=path)
            
            return {
                "status": "Screenshot saved",
                "path": path,
                "success": True
            }
        except Exception as e:
            return {"status": "Screenshot failed", "error": str(e), "success": False}
    
    async def close(self, session_id: Optional[str] = None) -> Dict[str, Any]:
        """Close the browser instance for a given session."""
        try:
            state = self._s(session_id)
            sid = session_id or DEFAULT_SESSION

            if state["browser"]:
                await state["browser"].close()
                state["browser"] = None
                state["page"] = None
                state["context"] = None
            
            if state["playwright"]:
                await state["playwright"].stop()
                state["playwright"] = None

            self.session_manager.remove(sid)
            
            return {
                "status": "Browser closed successfully",
                "session_id": sid,
                "success": True
            }
        except Exception as e:
            return {"status": "Failed to close browser", "error": str(e), "success": False}
    
    async def get_page_content(self, session_id: Optional[str] = None) -> Optional[str]:
        """Get current page HTML content."""
        state = self._s(session_id)
        if not state["page"]:
            return None
        return await state["page"].content()
    
    async def evaluate(self, script: str, session_id: Optional[str] = None) -> Any:
        """Execute JavaScript on the page."""
        state = self._s(session_id)
        if not state["page"]:
            return None
        return await state["page"].evaluate(script)
