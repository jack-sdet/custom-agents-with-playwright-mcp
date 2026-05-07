"""
Page Object Generator - Creates Page Object classes (C#) from inspected elements.
Generates complete, ready-to-use Microsoft.Playwright + NUnit page objects.
"""

import re
from typing import Any, Dict, List, Optional, Set, TYPE_CHECKING
from pathlib import Path

if TYPE_CHECKING:
    from tools.browser_tools import BrowserSessionManager

DEFAULT_SESSION = "default"


# C# reserved keywords (subset relevant for identifier collisions)
CS_RESERVED: Set[str] = {
    "abstract", "as", "base", "bool", "break", "byte", "case", "catch", "char",
    "checked", "class", "const", "continue", "decimal", "default", "delegate",
    "do", "double", "else", "enum", "event", "explicit", "extern", "false",
    "finally", "fixed", "float", "for", "foreach", "goto", "if", "implicit",
    "in", "int", "interface", "internal", "is", "lock", "long", "namespace",
    "new", "null", "object", "operator", "out", "override", "params", "private",
    "protected", "public", "readonly", "ref", "return", "sbyte", "sealed", "short",
    "sizeof", "stackalloc", "static", "string", "struct", "switch", "this", "throw",
    "true", "try", "typeof", "uint", "ulong", "unchecked", "unsafe", "ushort",
    "using", "virtual", "void", "volatile", "while", "page",
}


def _sanitize_csharp(name: str, *, pascal: bool = True) -> str:
    """Avoid C# reserved words & ensure leading char is a valid identifier."""
    if not name:
        return "Element" if pascal else "element"
    if name[0].isdigit():
        name = "_" + name
    if name.lower() in CS_RESERVED:
        name = "@" + name if not pascal else name + "_"
    return name


class PageObjectGenerator:
    """Generates Page Object Model C# classes from page elements."""

    def __init__(self, session_manager: "BrowserSessionManager"):
        self.session_manager = session_manager
        # Legacy accessor – points to the *default* session dict.
        self.state = session_manager.get(DEFAULT_SESSION)

    def _page(self, session_id: Optional[str] = None):
        return self.session_manager.get(session_id or DEFAULT_SESSION)["page"]

    async def generate_page_object(
        self,
        page_name: str,
        output_path: str,
        url: Optional[str] = None,
        include_methods: bool = True,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Generate a complete Page Object class (C#) from the current page.
        """
        try:
            page = self._page(session_id)
            if not page:
                return {
                    "status": "Browser not launched. Use browser_launch first.",
                    "success": False
                }

            if url:
                await page.goto(url, wait_until="domcontentloaded")

            elements = await self._extract_all_elements(session_id=session_id)
            categorized = self._categorize_elements(elements)

            class_name = self._to_pascal_case(page_name) + "Page"
            namespace = self._derive_namespace(output_path)
            code = self._generate_page_object_code(page_name, class_name, namespace, categorized, include_methods)

            output_dir = Path(output_path)
            output_dir.mkdir(parents=True, exist_ok=True)

            file_name = f"{class_name}.cs"
            file_path = output_dir / file_name
            file_path.write_text(code, encoding='utf-8')

            return {
                "status": "Page object generated successfully",
                "file_path": str(file_path),
                "page_name": page_name,
                "class_name": class_name,
                "namespace": namespace,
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

    def _derive_namespace(self, output_path: str) -> str:
        """Derive a C# namespace from the output directory path.
        Strategy: walk up from output_path looking for a directory containing a *.csproj;
        use that project name + the relative subfolder (PascalCased).
        Falls back to 'AutomationTests.Pages'.
        """
        try:
            p = Path(output_path).resolve()
            cur = p if p.is_dir() else p.parent
            # Search up for csproj
            for parent in [cur, *cur.parents]:
                csprojs = list(parent.glob("*.csproj"))
                if csprojs:
                    project_name = csprojs[0].stem
                    rel = cur.relative_to(parent)
                    parts = [project_name] + [self._to_pascal_case(part) for part in rel.parts if part]
                    return ".".join(p for p in parts if p)
            # Fallback
            tail = self._to_pascal_case(cur.name) or "Pages"
            return f"AutomationTests.{tail}"
        except Exception:
            return "AutomationTests.Pages"

    async def _extract_all_elements(self, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        script = """
        () => {
            const elements = [];
            const selectors = [
                'input:not([type="hidden"])', 'button', 'a[href]', 'select', 'textarea',
                '[role="button"]', '[role="link"]', '[role="textbox"]',
                '[role="checkbox"]', '[role="radio"]', '[onclick]', '[type="submit"]', 'form'
            ];
            const seen = new Set();
            selectors.forEach(selector => {
                document.querySelectorAll(selector).forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) return;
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
        page = self._page(session_id)
        return await page.evaluate(script)

    def _categorize_elements(self, elements: List[Dict[str, Any]]) -> Dict[str, List[Dict]]:
        categorized = {
            "inputs": [], "buttons": [], "links": [], "selects": [],
            "textareas": [], "forms": [], "other": []
        }

        for el in elements:
            tag = el.get("tagName", "")
            role = el.get("role", "")
            el_type = el.get("type", "")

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
        if element.get("text") and element.get("tagName") in ["button", "a"]:
            text = element["text"].replace('"', '\\"')
            return f'text="{text}"'
        tag = element.get("tagName", "div")
        if element.get("className"):
            first_class = element["className"].split()[0]
            return f'{tag}.{first_class}'
        return tag

    def _generate_locator_name(self, element: Dict[str, Any]) -> str:
        name_parts = []
        el_type = element.get("type", "")
        tag = element.get("tagName", "")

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
        name = re.sub(r'[^a-z0-9_]', '', name.lower())
        name = re.sub(r'_+', '_', name)
        name = name.strip('_')
        return name or "element"

    def _to_snake_case(self, text: str) -> str:
        text = re.sub(r'([a-z])([A-Z])', r'\1_\2', text)
        text = re.sub(r'[\s\-]+', '_', text)
        text = re.sub(r'[^a-zA-Z0-9_]', '', text)
        return text.lower()

    def _to_pascal_case(self, text: str) -> str:
        words = re.split(r'[\s_\-]+', text)
        return ''.join(word.capitalize() for word in words if word)

    def _generate_page_object_code(
        self,
        page_name: str,
        class_name: str,
        namespace: str,
        categorized: Dict[str, List[Dict]],
        include_methods: bool
    ) -> str:
        used_names: Set[str] = set()
        locator_decls: List[Dict[str, Any]] = []

        for category, elements in categorized.items():
            if not elements or category == "forms":
                continue
            for el in elements[:15]:
                base = el.get("locator_name", "element")
                pascal = _sanitize_csharp(self._to_pascal_case(base), pascal=True)
                final = pascal
                counter = 1
                while final in used_names:
                    final = f"{pascal}{counter}"
                    counter += 1
                used_names.add(final)

                el["pascal_name"] = final
                comment = ""
                if el.get("text"):
                    comment = f" // {el['text'][:30]}"
                elif el.get("placeholder"):
                    comment = f" // {el['placeholder'][:30]}"
                locator_decls.append({
                    "name": final,
                    "selector": el.get("locator", ""),
                    "category": category,
                    "comment": comment,
                    "element": el,
                })

        title = page_name.replace('_', ' ').title()

        code = f"""using Microsoft.Playwright;

namespace {namespace};

/// <summary>
/// {class_name} - Page Object Model.
/// Auto-generated by Playwright MCP Server.
///
/// Provides locators and methods for interacting with the {title} page.
/// Modify locators as needed if they change.
/// </summary>
public class {class_name} : BasePage
{{
    public string Path {{ get; }} = "/"; // Update with the actual route

"""

        # Locator properties grouped by category
        current_category = None
        for decl in locator_decls:
            if decl["category"] != current_category:
                current_category = decl["category"]
                code += f"    // {current_category.title()}\n"
            code += f"    public ILocator {decl['name']} {{ get; }}{decl['comment']}\n"

        # Constructor wires locators
        code += f"\n    public {class_name}(IPage page) : base(page)\n    {{\n"
        for decl in locator_decls:
            sel = decl["selector"].replace("\\", "\\\\").replace("\"", "\\\"")
            code += f"        {decl['name']} = page.Locator(\"{sel}\");\n"
        code += "    }\n"

        if include_methods:
            code += self._generate_methods(categorized)

        code += "}\n"
        return code

    def _generate_methods(self, categorized: Dict[str, List[Dict]]) -> str:
        code = "\n    // ==================== ACTIONS ====================\n"
        method_names: Set[str] = set()

        def unique(name: str) -> str:
            base = name
            n = 1
            while name in method_names:
                name = f"{base}{n}"
                n += 1
            method_names.add(name)
            return name

        def label_from(prop: str, suffix: str) -> str:
            base = prop
            if base.endswith(suffix):
                base = base[: -len(suffix)] or prop
            return base

        for el in categorized.get("inputs", [])[:10]:
            prop = el.get("pascal_name")
            if not prop:
                continue
            label = label_from(prop, "Input")
            method = unique(_sanitize_csharp(f"Enter{label}Async", pascal=True))
            input_type = el.get("type", "text")
            param = "password" if input_type == "password" else "text"
            code += (
                f"\n    public Task {method}(string {param})\n"
                f"        => {prop}.FillAsync({param});\n"
            )

        for el in categorized.get("buttons", [])[:10]:
            prop = el.get("pascal_name")
            if not prop:
                continue
            label = label_from(prop, "Btn")
            method = unique(_sanitize_csharp(f"Click{label}Async", pascal=True))
            code += (
                f"\n    public Task {method}()\n"
                f"        => {prop}.ClickAsync();\n"
            )

        for el in categorized.get("links", [])[:5]:
            prop = el.get("pascal_name")
            if not prop:
                continue
            label = label_from(prop, "Link")
            method = unique(_sanitize_csharp(f"Click{label}Async", pascal=True))
            code += (
                f"\n    public Task {method}()\n"
                f"        => {prop}.ClickAsync();\n"
            )

        for el in categorized.get("selects", [])[:5]:
            prop = el.get("pascal_name")
            if not prop:
                continue
            label = label_from(prop, "Select")
            method = unique(_sanitize_csharp(f"Select{label}Async", pascal=True))
            code += (
                f"\n    public Task<IReadOnlyList<string>> {method}(string value)\n"
                f"        => {prop}.SelectOptionAsync(value);\n"
            )

        code += (
            "\n    // ==================== VERIFICATIONS ====================\n"
            "\n    public Task VerifyPageLoadedAsync()\n"
            "        => WaitForPageLoadAsync();\n"
        )
        return code


class LocatorValidator:
    """Validates locators work on the current page."""

    def __init__(self, session_manager: "BrowserSessionManager"):
        self.session_manager = session_manager
        # Legacy accessor – points to the *default* session dict.
        self.state = session_manager.get(DEFAULT_SESSION)

    def _page(self, session_id: Optional[str] = None):
        return self.session_manager.get(session_id or DEFAULT_SESSION)["page"]

    async def validate_locators(
        self,
        locators: List[str],
        url: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            page = self._page(session_id)
            if not page:
                return {"status": "Browser not launched", "success": False}

            if url:
                await page.goto(url, wait_until="domcontentloaded")

            results = []
            passed = 0
            failed = 0

            for locator in locators:
                try:
                    element = page.locator(locator)
                    count = await element.count()

                    if count == 0:
                        results.append({"locator": locator, "status": "not_found", "count": 0, "valid": False})
                        failed += 1
                    elif count == 1:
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
                    results.append({"locator": locator, "status": "error", "error": str(e), "valid": False})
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
            return {"status": "Validation failed", "error": str(e), "success": False}

    # ---- Self-healing locator ranking constants ----
    _STRATEGY_BASE_SCORE = {
        "test-id": 1.00,
        "role+name": 0.85,
        "label": 0.78,
        "placeholder": 0.75,
        "aria-label": 0.72,
        "id": 0.70,
        "name": 0.65,
        "css": 0.55,
        "text": 0.50,
        "xpath": 0.30,
    }
    _AUTO_APPLY_THRESHOLD = 0.90
    # Strategies that are NEVER auto-applied regardless of score
    _NEVER_AUTO_APPLY = {"xpath", "css", "text"}
    # Patterns that suggest auto-generated/unstable identifiers
    _UNSTABLE_VALUE_PATTERNS = [
        re.compile(r"[a-f0-9]{8,}"),       # hex hashes (e.g. css-1a2b3c4d)
        re.compile(r"^css-[a-z0-9]+$"),    # emotion/styled-components
        re.compile(r"jss\d+"),             # MUI JSS classes
        re.compile(r"sc-[a-z0-9]+", re.I), # styled-components
        re.compile(r"_ngcontent-"),        # Angular
        re.compile(r"ember\d+"),           # Ember
    ]

    def _is_unstable_value(self, value: Optional[str]) -> bool:
        if not value:
            return False
        return any(p.search(value) for p in self._UNSTABLE_VALUE_PATTERNS)

    def _score_candidate(
        self,
        strategy: str,
        match_count: int,
        raw_value: Optional[str],
    ) -> float:
        score = self._STRATEGY_BASE_SCORE.get(strategy, 0.40)
        # Penalize ambiguous matches.
        if match_count == 0:
            return 0.0
        if match_count > 1:
            score -= 0.25 + min(0.20, 0.05 * (match_count - 1))
        # Penalize auto-generated identifiers.
        if self._is_unstable_value(raw_value):
            score -= 0.30
        return max(0.0, min(1.0, round(score, 3)))

    def _build_candidates(self, similar: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Turn raw DOM matches into ranked locator candidates."""
        seen: Set[str] = set()
        candidates: List[Dict[str, Any]] = []

        for el in similar:
            tag = (el.get("tag") or "div").lower()
            options: List[Dict[str, Any]] = []

            test_id = el.get("dataTestId")
            if test_id:
                options.append({
                    "strategy": "test-id",
                    "locator": f'[data-testid="{test_id}"]',
                    "playwright_csharp": f'GetByTestId("{test_id}")',
                    "raw_value": test_id,
                    "match_count": int(el.get("testIdMatchCount", 1) or 1),
                })
            role = el.get("role")
            accessible_name = el.get("accessibleName") or el.get("text")
            if role and accessible_name:
                safe_name = accessible_name.replace('"', '\\"')
                options.append({
                    "strategy": "role+name",
                    "locator": f'role={role}[name="{safe_name}"]',
                    "playwright_csharp": (
                        f'GetByRole(AriaRole.{role.capitalize()}, '
                        f'new() {{ Name = "{safe_name}" }})'
                    ),
                    "raw_value": accessible_name,
                    "match_count": int(el.get("roleMatchCount", 1) or 1),
                })
            label = el.get("label") or el.get("for")
            if label:
                safe_label = label.replace('"', '\\"')
                options.append({
                    "strategy": "label",
                    "locator": f'label={safe_label}',
                    "playwright_csharp": f'GetByLabel("{safe_label}")',
                    "raw_value": label,
                    "match_count": int(el.get("labelMatchCount", 1) or 1),
                })
            placeholder = el.get("placeholder")
            if placeholder:
                safe_ph = placeholder.replace('"', '\\"')
                options.append({
                    "strategy": "placeholder",
                    "locator": f'[placeholder="{safe_ph}"]',
                    "playwright_csharp": f'GetByPlaceholder("{safe_ph}")',
                    "raw_value": placeholder,
                    "match_count": int(el.get("placeholderMatchCount", 1) or 1),
                })
            aria_label = el.get("ariaLabel")
            if aria_label:
                safe_al = aria_label.replace('"', '\\"')
                options.append({
                    "strategy": "aria-label",
                    "locator": f'[aria-label="{safe_al}"]',
                    "playwright_csharp": f'Locator("[aria-label=\\"{safe_al}\\"]")',
                    "raw_value": aria_label,
                    "match_count": int(el.get("ariaLabelMatchCount", 1) or 1),
                })
            el_id = el.get("id")
            if el_id and not self._is_unstable_value(el_id):
                options.append({
                    "strategy": "id",
                    "locator": f'#{el_id}',
                    "playwright_csharp": f'Locator("#{el_id}")',
                    "raw_value": el_id,
                    "match_count": int(el.get("idMatchCount", 1) or 1),
                })
            el_name = el.get("name")
            if el_name:
                options.append({
                    "strategy": "name",
                    "locator": f'[name="{el_name}"]',
                    "playwright_csharp": f'Locator("[name=\\"{el_name}\\"]")',
                    "raw_value": el_name,
                    "match_count": int(el.get("nameMatchCount", 1) or 1),
                })
            class_name = (el.get("className") or "").strip()
            if class_name:
                first_class = class_name.split()[0]
                if not self._is_unstable_value(first_class):
                    options.append({
                        "strategy": "css",
                        "locator": f'{tag}.{first_class}',
                        "playwright_csharp": f'Locator("{tag}.{first_class}")',
                        "raw_value": first_class,
                        "match_count": int(el.get("classMatchCount", 2) or 2),
                    })

            for opt in options:
                key = opt["locator"]
                if key in seen:
                    continue
                seen.add(key)
                opt["confidence"] = self._score_candidate(
                    opt["strategy"], opt["match_count"], opt.get("raw_value")
                )
                opt["element_tag"] = tag
                candidates.append(opt)

        candidates.sort(key=lambda c: c["confidence"], reverse=True)
        return candidates

    async def suggest_fix(self, broken_locator: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        try:
            page = self._page(session_id)
            if not page:
                return {"status": "Browser not launched", "success": False}

            script = """
            (brokenLocator) => {
                const suggestions = [];
                let searchTerms = [];

                const idMatch = brokenLocator.match(/#([a-zA-Z0-9_-]+)/);
                if (idMatch) searchTerms.push(idMatch[1]);

                const classMatch = brokenLocator.match(/\\.([a-zA-Z0-9_-]+)/);
                if (classMatch) searchTerms.push(classMatch[1]);

                const nameMatch = brokenLocator.match(/\\[name="([^"]+)"\\]/);
                if (nameMatch) searchTerms.push(nameMatch[1]);

                const testIdMatch = brokenLocator.match(/data-testid="([^"]+)"/);
                if (testIdMatch) searchTerms.push(testIdMatch[1]);

                const textMatch = brokenLocator.match(/text="?([^"\\]]+)"?/);
                if (textMatch) searchTerms.push(textMatch[1]);

                const accessibleNameOf = (el) => {
                    return el.getAttribute('aria-label')
                        || (el.labels && el.labels[0] && el.labels[0].innerText)
                        || (el.innerText || el.textContent || '').trim().substring(0, 60)
                        || '';
                };

                const countMatches = (sel) => {
                    try { return document.querySelectorAll(sel).length; } catch (e) { return 0; }
                };

                const allElements = document.querySelectorAll('input, button, a, select, textarea, [role]');

                allElements.forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) return;
                    const attrs = [el.id, el.name, el.className, el.placeholder, el.getAttribute('aria-label'), accessibleNameOf(el)];
                    const attrStr = attrs.join(' ').toLowerCase();
                    let matched = searchTerms.length === 0;
                    for (const term of searchTerms) {
                        if (term && attrStr.includes(term.toLowerCase())) { matched = true; break; }
                    }
                    if (!matched) return;

                    const testId = el.getAttribute('data-testid')
                        || el.getAttribute('data-test-id')
                        || el.getAttribute('data-cy') || '';
                    const role = el.getAttribute('role')
                        || (el.tagName === 'BUTTON' ? 'button'
                          : el.tagName === 'A' ? 'link'
                          : (el.tagName === 'INPUT' && el.type !== 'hidden') ? 'textbox'
                          : '');

                    suggestions.push({
                        tag: el.tagName.toLowerCase(),
                        id: el.id || '',
                        name: el.name || '',
                        className: typeof el.className === 'string' ? el.className : '',
                        placeholder: el.placeholder || '',
                        ariaLabel: el.getAttribute('aria-label') || '',
                        dataTestId: testId,
                        role: role,
                        accessibleName: accessibleNameOf(el),
                        label: (el.labels && el.labels[0]) ? el.labels[0].innerText.trim() : '',
                        for: el.getAttribute('for') || '',
                        text: (el.innerText || el.textContent || '').trim().substring(0, 60),
                        // Match-count probes (used for confidence scoring)
                        testIdMatchCount: testId ? countMatches('[data-testid="' + testId + '"]') : 0,
                        idMatchCount: el.id ? countMatches('#' + CSS.escape(el.id)) : 0,
                        nameMatchCount: el.name ? countMatches('[name="' + el.name + '"]') : 0,
                        placeholderMatchCount: el.placeholder ? countMatches('[placeholder="' + el.placeholder + '"]') : 0,
                        ariaLabelMatchCount: el.getAttribute('aria-label') ? countMatches('[aria-label="' + el.getAttribute('aria-label') + '"]') : 0,
                        classMatchCount: (typeof el.className === 'string' && el.className.trim()) ? countMatches(el.tagName.toLowerCase() + '.' + el.className.trim().split(/\\s+/)[0]) : 0,
                        roleMatchCount: 1
                    });
                });
                return suggestions.slice(0, 10);
            }
            """

            similar = await page.evaluate(script, broken_locator)
            candidates = self._build_candidates(similar)

            top = candidates[0] if candidates else None
            auto_apply_safe = bool(
                top
                and top["confidence"] >= self._AUTO_APPLY_THRESHOLD
                and top["match_count"] == 1
                and top["strategy"] not in self._NEVER_AUTO_APPLY
            )

            # Backwards-compatible flat list of selector strings
            suggested_alternatives = [c["locator"] for c in candidates]

            return {
                "status": "Suggestions generated",
                "broken_locator": broken_locator,
                "candidates": candidates,
                "top_candidate": top,
                "auto_apply_safe": auto_apply_safe,
                "auto_apply_threshold": self._AUTO_APPLY_THRESHOLD,
                "policy": {
                    "priority": list(self._STRATEGY_BASE_SCORE.keys()),
                    "never_auto_apply": sorted(self._NEVER_AUTO_APPLY),
                },
                # Legacy fields preserved so existing callers keep working
                "similar_elements": similar,
                "suggested_alternatives": suggested_alternatives,
                "success": True,
            }

        except Exception as e:
            return {"status": "Suggestion failed", "error": str(e), "success": False}
