"""
Page Object Generator - Creates Page Object classes (C#) from inspected elements.
Generates complete, ready-to-use Microsoft.Playwright + NUnit page objects.
"""

import re
from typing import Any, Dict, List, Optional, Set
from pathlib import Path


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

    def __init__(self, browser_state: Dict[str, Any]):
        self.state = browser_state

    async def generate_page_object(
        self,
        page_name: str,
        output_path: str,
        url: Optional[str] = None,
        include_methods: bool = True
    ) -> Dict[str, Any]:
        """
        Generate a complete Page Object class (C#) from the current page.
        """
        try:
            if not self.state["page"]:
                return {
                    "status": "Browser not launched. Use browser_launch first.",
                    "success": False
                }

            if url:
                await self.state["page"].goto(url, wait_until="domcontentloaded")

            elements = await self._extract_all_elements()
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

    async def _extract_all_elements(self) -> List[Dict[str, Any]]:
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
        return await self.state["page"].evaluate(script)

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

    def __init__(self, browser_state: Dict[str, Any]):
        self.state = browser_state

    async def validate_locators(
        self,
        locators: List[str],
        url: Optional[str] = None
    ) -> Dict[str, Any]:
        try:
            if not self.state["page"]:
                return {"status": "Browser not launched", "success": False}

            if url:
                await self.state["page"].goto(url, wait_until="domcontentloaded")

            results = []
            passed = 0
            failed = 0

            for locator in locators:
                try:
                    element = self.state["page"].locator(locator)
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

    async def suggest_fix(self, broken_locator: str) -> Dict[str, Any]:
        try:
            if not self.state["page"]:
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

                const allElements = document.querySelectorAll('input, button, a, select, textarea, [role]');

                allElements.forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) return;
                    const attrs = [el.id, el.name, el.className, el.placeholder, el.getAttribute('aria-label')];
                    const attrStr = attrs.join(' ').toLowerCase();
                    for (const term of searchTerms) {
                        if (attrStr.includes(term.toLowerCase())) {
                            suggestions.push({
                                id: el.id, name: el.name, className: el.className,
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
            return {"status": "Suggestion failed", "error": str(e), "success": False}
