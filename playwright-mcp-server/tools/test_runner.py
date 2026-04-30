"""
Test Runner - Executes and validates Playwright C# (NUnit) tests.
Runs tests via `dotnet test` and handles locator fixing.
"""

import subprocess
import re
import os
from typing import Any, Dict, List, Optional
from pathlib import Path


# 5-minute default to accommodate first-run NuGet restore + MSBuild + JIT
DEFAULT_TEST_TIMEOUT_SECONDS = 300


class TestRunner:
    """Runs Playwright C# tests and validates them."""

    def __init__(self):
        self.test_project_root: Optional[Path] = None

    @staticmethod
    def _find_project_root(start: Path) -> Path:
        """Walk up from a test file to find the directory containing a *.csproj or *.sln."""
        current = start if start.is_dir() else start.parent
        for parent in [current, *current.parents]:
            if any(parent.glob("*.csproj")) or any(parent.glob("*.sln")):
                return parent
        # Fallback
        return start.parent.parent if start.parent.name == "Tests" else start.parent

    async def run_test(self, test_file: str) -> Dict[str, Any]:
        """
        Run a Playwright C# test class via `dotnet test --filter`.

        Args:
            test_file: Absolute path to *.cs test file (or just the project directory).

        Returns:
            Test execution results.
        """
        try:
            test_path = Path(test_file)

            if not test_path.exists():
                return {
                    "status": "Test file not found",
                    "path": str(test_path),
                    "success": False
                }

            project_root = self._find_project_root(test_path)
            settings_file = project_root / ".runsettings"

            # Build a class-name filter from the file stem (e.g., "LoginTests.cs" -> filter "LoginTests")
            cmd_parts = ["dotnet", "test"]
            if settings_file.exists():
                cmd_parts += ["--settings", ".runsettings"]
            cmd_parts += ["--logger", "console;verbosity=normal", "--nologo"]

            if test_path.is_file() and test_path.suffix.lower() == ".cs":
                class_name = test_path.stem
                cmd_parts += ["--filter", f"FullyQualifiedName~{class_name}"]

            # On Windows, use shell=True so dotnet is resolved from PATH
            cmd = " ".join(f'"{p}"' if " " in p else p for p in cmd_parts)

            result = subprocess.run(
                cmd,
                cwd=str(project_root),
                capture_output=True,
                text=True,
                timeout=DEFAULT_TEST_TIMEOUT_SECONDS,
                shell=True
            )

            output = result.stdout
            errors = result.stderr
            combined = output + "\n" + errors

            # Parse "Passed!  - Failed: 0, Passed: 3, Skipped: 0, Total: 3"
            passed_count = 0
            failed_count = 0
            skipped_count = 0
            m = re.search(r'Passed:\s*(\d+)', combined)
            if m:
                passed_count = int(m.group(1))
            m = re.search(r'Failed:\s*(\d+)', combined)
            if m:
                failed_count = int(m.group(1))
            m = re.search(r'Skipped:\s*(\d+)', combined)
            if m:
                skipped_count = int(m.group(1))

            passed = result.returncode == 0 and failed_count == 0 and passed_count > 0
            failed = failed_count > 0 or (result.returncode != 0 and passed_count == 0)

            locator_errors = self._detect_locator_errors(combined)
            missing_browsers = self._detect_missing_browsers(combined)

            response: Dict[str, Any] = {
                "status": "Test executed",
                "passed": passed,
                "failed": failed,
                "passed_count": passed_count,
                "failed_count": failed_count,
                "skipped_count": skipped_count,
                "has_locator_errors": len(locator_errors) > 0,
                "locator_errors": locator_errors,
                "output": output,
                "errors": errors,
                "exit_code": result.returncode,
                "success": True
            }

            if missing_browsers:
                response["missing_browsers"] = True
                response["hint"] = (
                    "Playwright browsers are not installed. After `dotnet build`, run: "
                    "`pwsh bin/Debug/net8.0/playwright.ps1 install` "
                    "(Linux/macOS without pwsh: `dotnet bin/Debug/net8.0/playwright.dll install`)."
                )

            return response

        except subprocess.TimeoutExpired:
            return {
                "status": "Test execution timeout",
                "success": False,
                "error": f"Test took longer than {DEFAULT_TEST_TIMEOUT_SECONDS} seconds"
            }
        except FileNotFoundError as e:
            return {
                "status": "Runner not found",
                "error": f"Could not invoke 'dotnet'. Ensure .NET SDK 8+ is installed and on PATH. Detail: {e}",
                "success": False
            }
        except Exception as e:
            return {
                "status": "Test execution failed",
                "error": str(e),
                "success": False
            }

    def _detect_locator_errors(self, output: str) -> List[Dict[str, str]]:
        """Detect Playwright locator errors in `dotnet test` output."""
        errors = []
        # Microsoft.Playwright.PlaywrightException messages, e.g.:
        #   Timeout 30000ms exceeded.
        #   waiting for Locator("#user-name")
        # Match Locator("...") (PascalCase) and locator("...") (lowercase from JS-style errors)
        patterns = [
            r'(?:L|l)ocator\("([^"]+)"\)[^\n]*?(?:Timeout|did not match|not found)',
            r'TimeoutException[^\n]*?(?:L|l)ocator\("([^"]+)"\)',
            r'waiting for[^\n]*?(?:L|l)ocator\("([^"]+)"\)',
            r'PlaywrightException[^\n]*?(?:L|l)ocator\("([^"]+)"\)',
        ]
        seen = set()
        for pattern in patterns:
            for match in re.finditer(pattern, output, re.IGNORECASE | re.DOTALL):
                sel = match.group(1)
                if sel in seen:
                    continue
                seen.add(sel)
                etype = "timeout" if "timeout" in match.group(0).lower() else "not_found"
                errors.append({"locator": sel, "type": etype})
        return errors

    @staticmethod
    def _detect_missing_browsers(output: str) -> bool:
        return ("Executable doesn't exist" in output) or \
               ("playwright.ps1 install" in output) or \
               ("playwright install" in output.lower() and "browsers" in output.lower())

    @staticmethod
    def _read_url_from_page_object(page_object_file: str) -> Optional[str]:
        """Extract the `Url` constant declared on a generated Page Object .cs file.

        Supports both:
            public string Url { get; } = "https://example.com/path";
            public const string Url = "https://example.com/path";
        """
        try:
            path = Path(page_object_file)
            if not path.exists():
                return None
            text = path.read_text(encoding="utf-8")
            patterns = [
                r'public\s+string\s+Url\s*\{\s*get;\s*\}\s*=\s*"([^"]+)"',
                r'public\s+const\s+string\s+Url\s*=\s*"([^"]+)"',
                r'public\s+static\s+(?:readonly\s+)?string\s+Url\s*=\s*"([^"]+)"',
            ]
            for pattern in patterns:
                m = re.search(pattern, text)
                if m:
                    return m.group(1)
        except Exception:
            return None
        return None

    async def fix_locators(
        self,
        test_file: str,
        page_object_file: str,
        browser_tools: Any,
        element_inspector: Any,
        url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Fix broken locators by re-inspecting the page and rewriting the page object .cs file.

        `url` is optional: if omitted, the Page Object's `Url` constant is used.
        """
        try:
            test_result = await self.run_test(test_file)

            if not test_result.get("has_locator_errors"):
                return {
                    "status": "No locator errors detected",
                    "test_passed": test_result.get("passed", False),
                    "success": True
                }

            broken_locators = test_result.get("locator_errors", [])

            resolved_url = url or self._read_url_from_page_object(page_object_file)
            if not resolved_url:
                return {
                    "status": "Cannot heal: no URL provided and no `Url` constant found in Page Object",
                    "page_object_file": page_object_file,
                    "broken_locators": broken_locators,
                    "success": False,
                }

            if not browser_tools.state["browser"]:
                await browser_tools.launch()
            await browser_tools.navigate(resolved_url)

            purposes = [self._extract_purpose_from_locator(loc["locator"]) for loc in broken_locators]

            new_locators: Dict[str, Dict[str, str]] = {}
            for purpose in purposes:
                inspection = await element_inspector.inspect(purpose)
                if inspection.get("success") and inspection.get("elements"):
                    best = inspection["elements"][0]
                    new_locators[purpose] = best.get("locator", {})

            if new_locators:
                self._update_page_object(page_object_file, broken_locators, new_locators)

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
        clean = re.sub(r'[#.\[\]\'\"=]', ' ', locator)
        words = [w for w in clean.split() if len(w) > 2]
        return ' '.join(words[:3]) if words else 'element'

    def _update_page_object(
        self,
        page_object_file: str,
        broken_locators: List[Dict[str, str]],
        new_locators: Dict[str, Dict[str, str]]
    ):
        """Replace broken selectors inside C# `page.Locator("...")` (or `Locator("...")`) calls."""
        try:
            page_path = Path(page_object_file)
            if not page_path.exists():
                return

            content = page_path.read_text(encoding='utf-8')
            new_selectors = [v.get("playwright", "") for v in new_locators.values() if v.get("playwright")]

            for broken, new_sel in zip([b["locator"] for b in broken_locators], new_selectors):
                if not new_sel:
                    continue
                # Escape selector for embedding in C# double-quoted string
                cs_safe = new_sel.replace("\\", "\\\\").replace("\"", "\\\"")
                escaped = re.escape(broken)
                # Match Locator("broken") - PascalCase only (C# convention)
                pattern = rf'Locator\(\s*"{escaped}"\s*\)'
                replacement = f'Locator("{cs_safe}")'
                content = re.sub(pattern, replacement, content)

            page_path.write_text(content, encoding='utf-8')

        except Exception as e:
            print(f"Error updating page object: {e}")
