"""
Test Generator - Creates C# (NUnit + Microsoft.Playwright) test files and page objects.
Generates complete POM-style tests based on inspected elements.
"""

import re
from typing import Any, Dict, List, Optional, Set
from pathlib import Path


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
    if not name:
        return "Element" if pascal else "element"
    if name[0].isdigit():
        name = "_" + name
    if name.lower() in CS_RESERVED:
        name = name + "_"
    return name


class TestGenerator:
    """Generates C# (NUnit) test files and page object classes."""

    def __init__(self):
        self.test_project_root: Optional[Path] = None
        self.tests_dir: Optional[Path] = None
        self.pages_dir: Optional[Path] = None

    def _setup_paths(self, output_path: Optional[str] = None):
        if output_path:
            self.test_project_root = Path(output_path)
        else:
            self.test_project_root = Path.cwd()
        self.tests_dir = self.test_project_root / "Tests"
        self.pages_dir = self.test_project_root / "Pages"

    @staticmethod
    def _to_pascal_case(text: str) -> str:
        words = re.split(r'[\s_\-\.]+', text)
        return ''.join(w.capitalize() for w in words if w) or "Element"

    def _derive_namespace(self) -> str:
        """Find a *.csproj walking up from test_project_root and return ProjectName."""
        try:
            cur = self.test_project_root.resolve()
            for parent in [cur, *cur.parents]:
                csprojs = list(parent.glob("*.csproj"))
                if csprojs:
                    return csprojs[0].stem
            return self._to_pascal_case(cur.name) or "AutomationTests"
        except Exception:
            return "AutomationTests"

    async def create_test(
        self,
        test_name: str,
        url: str,
        steps: List[str],
        browser_tools: Any,
        element_inspector: Any,
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a complete C# NUnit test with page object."""
        try:
            self._setup_paths(output_path)
            self.tests_dir.mkdir(parents=True, exist_ok=True)
            self.pages_dir.mkdir(parents=True, exist_ok=True)

            base_namespace = self._derive_namespace()
            page_class = self._to_pascal_case(test_name) + "Page"
            test_class = self._to_pascal_case(test_name) + "Tests"

            test_file = self.tests_dir / f"{test_class}.cs"
            page_file = self.pages_dir / f"{page_class}.cs"

            if test_file.exists():
                return {
                    "status": "Test already exists",
                    "test_file": str(test_file),
                    "page_file": str(page_file),
                    "success": False,
                    "message": "Test file already exists. Use a different name or delete the existing file."
                }

            if not browser_tools.state["browser"]:
                await browser_tools.launch()

            await browser_tools.navigate(url)

            elements_by_step: Dict[str, List[Dict[str, Any]]] = {}
            for step in steps:
                inspection = await element_inspector.inspect(step)
                if inspection.get("success"):
                    elements_by_step[step] = inspection.get("elements", [])

            page_object_code = self._generate_page_object(
                test_name, page_class, base_namespace, url, elements_by_step
            )
            test_code = self._generate_test_file(
                test_name, test_class, page_class, base_namespace, steps, elements_by_step
            )

            page_file.write_text(page_object_code, encoding='utf-8')
            test_file.write_text(test_code, encoding='utf-8')

            return {
                "status": "Test created successfully",
                "test_file": str(test_file),
                "page_file": str(page_file),
                "namespace": base_namespace,
                "page_class": page_class,
                "test_class": test_class,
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

    def _step_to_method_name(self, step: str) -> str:
        return _sanitize_csharp(self._to_pascal_case(step) + "Async", pascal=True)

    def _generate_page_object(
        self,
        test_name: str,
        page_class: str,
        base_namespace: str,
        url: str,
        elements_by_step: Dict[str, List[Dict[str, Any]]]
    ) -> str:
        """Generate C# page object class code."""
        used_names: Set[str] = set()
        locator_decls: List[Dict[str, Any]] = []

        for step, elements in elements_by_step.items():
            if not elements:
                continue
            for i, elem_data in enumerate(elements[:3]):
                locator_obj = elem_data.get('locator', {})
                element_info = elem_data.get('element', {})
                selector = locator_obj.get('playwright', '')
                if not selector:
                    continue
                base = self._to_pascal_case(step)
                if i > 0:
                    base = f"{base}{i}"
                base = _sanitize_csharp(base + "Locator", pascal=True)
                final = base
                n = 1
                while final in used_names:
                    final = f"{base}{n}"
                    n += 1
                used_names.add(final)
                locator_decls.append({
                    "name": final,
                    "selector": selector,
                    "description": elem_data.get('description', ''),
                    "step": step,
                    "is_primary": (i == 0),
                    "tag": element_info.get('tagName', ''),
                    "type": element_info.get('type', ''),
                })

        title = test_name.replace('_', ' ').title()

        code = f"""using Microsoft.Playwright;

namespace {base_namespace}.Pages;

/// <summary>
/// Page Object for {title}.
/// Auto-generated by Playwright MCP Server.
/// </summary>
public class {page_class}
{{
    public IPage Page {{ get; }}
    public string Url {{ get; }} = "{url}";

"""

        for decl in locator_decls:
            comment = f" // {decl['description']}" if decl['description'] else ""
            code += f"    public ILocator {decl['name']} {{ get; }}{comment}\n"

        # Constructor
        code += f"\n    public {page_class}(IPage page)\n    {{\n        Page = page;\n"
        for decl in locator_decls:
            sel = decl["selector"].replace("\\", "\\\\").replace("\"", "\\\"")
            code += f"        {decl['name']} = page.Locator(\"{sel}\");\n"
        code += "    }\n"

        # NavigateAsync
        code += (
            "\n    public Task NavigateAsync()\n"
            "        => Page.GotoAsync(Url);\n"
        )

        seen_methods: Set[str] = set()
        for step, elements in elements_by_step.items():
            if not elements:
                continue
            method_name = self._step_to_method_name(step)
            base_method = method_name
            n = 1
            while method_name in seen_methods:
                method_name = f"{base_method}{n}"
                n += 1
            seen_methods.add(method_name)

            primary = next(
                (d for d in locator_decls if d["step"] == step and d["is_primary"]),
                None
            )
            if not primary:
                continue
            tag = primary["tag"]
            el_type = primary["type"]
            description = elements[0].get('description', '')
            doc = f"\n    /// <summary>{description}</summary>\n" if description else "\n"

            if tag in ['input', 'textarea']:
                if el_type == 'password':
                    code += (
                        f"{doc}"
                        f"    public Task {method_name}(string password)\n"
                        f"        => {primary['name']}.FillAsync(password);\n"
                    )
                else:
                    code += (
                        f"{doc}"
                        f"    public Task {method_name}(string text)\n"
                        f"        => {primary['name']}.FillAsync(text);\n"
                    )
            else:
                code += (
                    f"{doc}"
                    f"    public Task {method_name}()\n"
                    f"        => {primary['name']}.ClickAsync();\n"
                )

        code += "}\n"
        return code

    def _generate_test_file(
        self,
        test_name: str,
        test_class: str,
        page_class: str,
        base_namespace: str,
        steps: List[str],
        elements_by_step: Dict[str, List[Dict[str, Any]]]
    ) -> str:
        """Generate NUnit C# test class."""
        instance_name = _sanitize_csharp(self._to_pascal_case(test_name) + "Page", pascal=True)
        # camelCase the local var
        instance_var = instance_name[0].lower() + instance_name[1:]
        title = test_name.replace('_', ' ').title()
        test_method = _sanitize_csharp(self._to_pascal_case(test_name) + "Async", pascal=True)

        code = f"""using Microsoft.Playwright;
using Microsoft.Playwright.NUnit;
using NUnit.Framework;
using {base_namespace}.Pages;

namespace {base_namespace}.Tests;

/// <summary>
/// Tests for {title}.
/// Auto-generated by Playwright MCP Server.
/// </summary>
[TestFixture]
[Parallelizable(ParallelScope.Self)]
public class {test_class} : PageTest
{{
    [Test]
    [Category("Smoke")]
    public async Task {test_method}()
    {{
        var {instance_var} = new {page_class}(Page);
        await {instance_var}.NavigateAsync();

"""

        seen_methods: Set[str] = set()
        for i, step in enumerate(steps, 1):
            method_name = self._step_to_method_name(step)
            base_method = method_name
            n = 1
            while method_name in seen_methods:
                method_name = f"{base_method}{n}"
                n += 1
            seen_methods.add(method_name)

            elements = elements_by_step.get(step, [])
            if elements:
                element_info = elements[0].get('element', {})
                tag = element_info.get('tagName', '')
                el_type = element_info.get('type', '')
                if tag in ['input', 'textarea']:
                    if el_type == 'password':
                        code += f"        await {instance_var}.{method_name}(\"TestPassword123\");\n"
                    else:
                        slug = re.sub(r'[^a-z0-9]+', '_', step.lower()).strip('_') or "value"
                        code += f"        await {instance_var}.{method_name}(\"test_{slug}\");\n"
                else:
                    code += f"        await {instance_var}.{method_name}();\n"
            else:
                code += f"        // TODO: Implement step: {step}\n"
            code += f"        await Page.WaitForTimeoutAsync(500); // Step {i}\n\n"

        code += (
            "        // Verify test completed\n"
            "        // TODO: Add specific assertions based on expected outcome\n"
            "        Assert.That(Page.Url, Is.Not.Null.And.Not.Empty);\n"
            "    }\n"
            "}\n"
        )
        return code
