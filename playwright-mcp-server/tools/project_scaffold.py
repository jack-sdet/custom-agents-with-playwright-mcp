"""
Project Scaffold - Create complete Playwright C# (NUnit) project structure.
Helps teams without automation experience set up a proper C# Playwright test project.
"""

import re
import os
from typing import Any, Dict, Optional
from pathlib import Path


def _to_pascal_case(text: str) -> str:
    words = re.split(r'[\s_\-\.]+', text)
    return ''.join(w.capitalize() for w in words if w) or "AutomationTests"


class ProjectScaffold:
    """Creates complete Playwright C# (NUnit) project structures following best practices."""

    def __init__(self):
        pass

    async def create_project(
        self,
        project_path: str,
        project_name: str = "AutomationTests",
        base_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a complete Page Object Model C# test project structure.

        Args:
            project_path: Where to create the project
            project_name: Name of the project / .NET assembly / namespace (PascalCase recommended)
            base_url: Default base URL for tests

        Returns:
            Creation status with file paths
        """
        try:
            namespace = _to_pascal_case(project_name)
            root = Path(project_path) / namespace

            directories = {
                "Pages": root / "Pages",
                "Tests": root / "Tests",
                "Utils": root / "Utils",
                "Fixtures": root / "Fixtures",
                "Data": root / "Data",
                "TestResults": root / "TestResults",
            }

            for name, dir_path in directories.items():
                dir_path.mkdir(parents=True, exist_ok=True)

            files_created = []

            # 1. .csproj
            csproj = root / f"{namespace}.csproj"
            csproj.write_text(self._generate_csproj(), encoding='utf-8')
            files_created.append(str(csproj))

            # 2. .runsettings
            runsettings = root / ".runsettings"
            runsettings.write_text(self._generate_runsettings(base_url), encoding='utf-8')
            files_created.append(str(runsettings))

            # 3. appsettings.json
            appsettings = root / "appsettings.json"
            appsettings.write_text(self._generate_appsettings(base_url), encoding='utf-8')
            files_created.append(str(appsettings))

            # 4. .gitignore
            gitignore = root / ".gitignore"
            gitignore.write_text(self._generate_gitignore(), encoding='utf-8')
            files_created.append(str(gitignore))

            # 5. Base page class
            base_page = directories["Pages"] / "BasePage.cs"
            base_page.write_text(self._generate_base_page(namespace), encoding='utf-8')
            files_created.append(str(base_page))

            # 6. Sample test file
            sample_test = directories["Tests"] / "SampleTests.cs"
            sample_test.write_text(self._generate_sample_test(namespace, base_url), encoding='utf-8')
            files_created.append(str(sample_test))

            # 7. README
            readme = root / "README.md"
            readme.write_text(self._generate_readme(namespace, base_url), encoding='utf-8')
            files_created.append(str(readme))

            # 8. Helpers
            helpers = directories["Utils"] / "Helpers.cs"
            helpers.write_text(self._generate_helpers(namespace), encoding='utf-8')
            files_created.append(str(helpers))

            return {
                "status": "Project created successfully",
                "project_path": str(root),
                "namespace": namespace,
                "directories": {k: str(v) for k, v in directories.items()},
                "files_created": files_created,
                "next_steps": [
                    f"1. cd {root}",
                    "2. dotnet restore",
                    "3. dotnet build",
                    "4. pwsh bin/Debug/net8.0/playwright.ps1 install",
                    "5. dotnet test --settings .runsettings"
                ],
                "success": True
            }

        except Exception as e:
            return {
                "status": "Project creation failed",
                "error": str(e),
                "success": False
            }

    def _generate_csproj(self) -> str:
        return """<Project Sdk="Microsoft.NET.Sdk">

  <PropertyGroup>
    <TargetFramework>net8.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <IsPackable>false</IsPackable>
    <LangVersion>latest</LangVersion>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.Playwright" Version="1.45.0" />
    <PackageReference Include="Microsoft.Playwright.NUnit" Version="1.45.0" />
    <PackageReference Include="NUnit" Version="4.1.0" />
    <PackageReference Include="NUnit3TestAdapter" Version="4.5.0" />
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.10.0" />
    <PackageReference Include="Microsoft.Extensions.Configuration" Version="8.0.0" />
    <PackageReference Include="Microsoft.Extensions.Configuration.Json" Version="8.0.0" />
  </ItemGroup>

  <ItemGroup>
    <None Update="appsettings.json">
      <CopyToOutputDirectory>PreserveNewest</CopyToOutputDirectory>
    </None>
    <None Update=".runsettings">
      <CopyToOutputDirectory>Never</CopyToOutputDirectory>
    </None>
  </ItemGroup>

</Project>
"""

    def _generate_runsettings(self, base_url: Optional[str]) -> str:
        url = base_url or "http://localhost:3000"
        return f"""<?xml version="1.0" encoding="utf-8"?>
<RunSettings>
  <!-- Playwright NUnit-specific settings:
       https://playwright.dev/dotnet/docs/test-runners#nunit -->
  <NUnit>
    <NumberOfTestWorkers>4</NumberOfTestWorkers>
  </NUnit>
  <TestRunParameters>
    <Parameter name="BASE_URL" value="{url}" />
    <!-- Set to "false" to run with a visible browser -->
    <Parameter name="HEADLESS" value="true" />
    <!-- Slow down each Playwright operation by N ms -->
    <Parameter name="SLOW_MO" value="0" />
    <!-- Browser channel: chromium | firefox | webkit -->
    <Parameter name="BROWSER" value="chromium" />
  </TestRunParameters>
  <LoggerRunSettings>
    <Loggers>
      <Logger friendlyName="console" enabled="True" />
      <Logger friendlyName="trx" enabled="True">
        <Configuration>
          <LogFileName>test-results.trx</LogFileName>
        </Configuration>
      </Logger>
    </Loggers>
  </LoggerRunSettings>
</RunSettings>
"""

    def _generate_appsettings(self, base_url: Optional[str]) -> str:
        url = base_url or "http://localhost:3000"
        return f"""{{
  "BaseUrl": "{url}",
  "Browser": "chromium",
  "Headless": true,
  "SlowMo": 0,
  "TimeoutMs": 30000
}}
"""

    def _generate_gitignore(self) -> str:
        return """bin/
obj/
TestResults/
playwright-report/
*.user
*.suo
.vs/
.vscode/
.idea/
.env
*.log
.DS_Store
"""

    def _generate_base_page(self, namespace: str) -> str:
        return f"""using Microsoft.Playwright;

namespace {namespace}.Pages;

/// <summary>
/// Base Page Class - Foundation for all Page Objects.
/// All page objects should derive from this class.
/// Auto-generated by Playwright MCP Server.
/// </summary>
public abstract class BasePage
{{
    public IPage Page {{ get; }}
    public int DefaultTimeout {{ get; }} = 30_000;

    protected BasePage(IPage page)
    {{
        Page = page;
    }}

    /// <summary>Navigate to a path relative to BaseURL.</summary>
    public virtual async Task NavigateAsync(string path = "")
    {{
        await Page.GotoAsync(path);
        await WaitForPageLoadAsync();
    }}

    public Task WaitForPageLoadAsync()
        => Page.WaitForLoadStateAsync(LoadState.DOMContentLoaded);

    public Task<string> GetTitleAsync() => Page.TitleAsync();

    public string GetUrl() => Page.Url;

    public Task ClickAsync(string selector) => Page.ClickAsync(selector);

    public Task FillAsync(string selector, string text) => Page.FillAsync(selector, text);

    public async Task<string> GetTextAsync(string selector)
        => await Page.TextContentAsync(selector) ?? string.Empty;

    public Task<bool> IsVisibleAsync(string selector) => Page.IsVisibleAsync(selector);

    public Task WaitForElementAsync(string selector, int? timeout = null)
        => Page.WaitForSelectorAsync(selector, new() {{ Timeout = timeout ?? DefaultTimeout }});

    public Task TakeScreenshotAsync(string name)
        => Page.ScreenshotAsync(new() {{ Path = $"TestResults/{{name}}.png" }});

    // Assertions using Playwright Assertions class

    public Task ExpectVisibleAsync(string selector)
        => Assertions.Expect(Page.Locator(selector)).ToBeVisibleAsync();

    public Task ExpectTextAsync(string selector, string text)
        => Assertions.Expect(Page.Locator(selector)).ToHaveTextAsync(text);

    public Task ExpectUrlContainsAsync(string text)
        => Assertions.Expect(Page).ToHaveURLAsync(new System.Text.RegularExpressions.Regex(text));
}}
"""

    def _generate_sample_test(self, namespace: str, base_url: Optional[str]) -> str:
        url = base_url or "http://localhost:3000"
        return f"""using Microsoft.Playwright;
using Microsoft.Playwright.NUnit;
using NUnit.Framework;

namespace {namespace}.Tests;

/// <summary>
/// Sample Test - demonstrates the testing patterns and structure.
/// Auto-generated by Playwright MCP Server.
/// </summary>
[TestFixture]
[Parallelizable(ParallelScope.Self)]
public class SampleTests : PageTest
{{
    [Test]
    [Category("Smoke")]
    public async Task PageLoadsSuccessfully()
    {{
        await Page.GotoAsync("{url}");
        var title = await Page.TitleAsync();
        Assert.That(title, Is.Not.Empty);
    }}

    [Test]
    [Category("Smoke")]
    public async Task PageHasContent()
    {{
        await Page.GotoAsync("{url}");
        await Page.WaitForLoadStateAsync(LoadState.DOMContentLoaded);
        Assert.That(Page.Url, Is.Not.Null.And.Not.Empty);
    }}
}}

// Example of how to structure a login test
// Uncomment and adapt for your application:
//
// using {namespace}.Pages;
//
// [TestFixture]
// public class LoginTests : PageTest
// {{
//     [Test]
//     [Category("Smoke")]
//     public async Task ValidLoginRedirectsToDashboard()
//     {{
//         var login = new LoginPage(Page);
//         await login.NavigateAsync();
//         await login.EnterUsernameAsync("testuser");
//         await login.EnterPasswordAsync("password123");
//         await login.ClickLoginAsync();
//         await Assertions.Expect(Page).ToHaveURLAsync(new System.Text.RegularExpressions.Regex("dashboard"));
//     }}
// }}
"""

    def _generate_readme(self, namespace: str, base_url: Optional[str]) -> str:
        base_url_section = (
            f"Default base URL: `{base_url}`"
            if base_url
            else "Set your base URL in `appsettings.json` or via the `BASE_URL` test parameter in `.runsettings`."
        )
        return f"""# {namespace}

Playwright C# (NUnit) Automation Project - Auto-generated by Playwright MCP Server

## Project Structure

```
{namespace}/
├── Pages/                     # Page Object Model classes
│   └── BasePage.cs            # Base class for all pages
├── Tests/                     # NUnit test classes (*Tests.cs)
│   └── SampleTests.cs
├── Utils/                     # Helper utilities
├── Fixtures/                  # Test fixtures / data builders
├── Data/                      # Test data files
├── TestResults/               # TRX reports & screenshots (generated)
├── {namespace}.csproj
├── .runsettings               # Test runner parameters
├── appsettings.json           # Runtime configuration
└── README.md
```

## Quick Start

1. **Restore dependencies & build:**
   ```bash
   dotnet restore
   dotnet build
   ```

2. **Install Playwright browsers (one-time, after first build):**
   ```powershell
   pwsh bin/Debug/net8.0/playwright.ps1 install
   ```
   *(On Linux/macOS without `pwsh`: `dotnet bin/Debug/net8.0/playwright.dll install`)*

3. **Run tests:**
   ```bash
   # Run all tests
   dotnet test --settings .runsettings

   # Run only smoke-tagged tests
   dotnet test --settings .runsettings --filter "Category=Smoke"

   # Run with TRX report
   dotnet test --settings .runsettings --logger "trx;LogFileName=results.trx"
   ```

## Headed mode / slow-motion

Edit `.runsettings`:
```xml
<Parameter name="HEADLESS" value="false" />
<Parameter name="SLOW_MO" value="500" />
```
Or override per-run:
```bash
dotnet test --settings .runsettings -- TestRunParameters.Parameter\\(name=\\"HEADLESS\\",value=\\"false\\"\\)
```

## Creating Page Objects

1. Create a new file in `Pages/` (e.g., `LoginPage.cs`)
2. Derive from `BasePage`
3. Define `ILocator` properties
4. Add async interaction methods

Example:
```csharp
using Microsoft.Playwright;

namespace {namespace}.Pages;

public class LoginPage : BasePage
{{
    public string Path {{ get; }} = "/login";

    public ILocator UsernameInput {{ get; }}
    public ILocator PasswordInput {{ get; }}
    public ILocator LoginButton {{ get; }}

    public LoginPage(IPage page) : base(page)
    {{
        UsernameInput = page.Locator("#username");
        PasswordInput = page.Locator("#password");
        LoginButton = page.Locator("button[type='submit']");
    }}

    public Task EnterUsernameAsync(string username) => UsernameInput.FillAsync(username);
    public Task EnterPasswordAsync(string password) => PasswordInput.FillAsync(password);
    public Task ClickLoginAsync() => LoginButton.ClickAsync();
}}
```

## Best Practices

1. One page object per page/component (`<Name>Page.cs`)
2. Keep locators as `ILocator` properties initialized in the constructor
3. Use `async Task` / `Async` suffix for all interaction methods
4. Tag tests with `[Category("Smoke")]` / `[Category("Regression")]` for filtering
5. Inherit test classes from `Microsoft.Playwright.NUnit.PageTest` for built-in `Page`/`Context`/`Browser` properties

## Base URL

{base_url_section}

## Reports

After `dotnet test`, find TRX results in `TestResults/`. View with the .NET Test Explorer in VS / Rider, or convert to HTML with `trx2html`.
"""

    def _generate_helpers(self, namespace: str) -> str:
        return f"""using System.Text.Json;

namespace {namespace}.Utils;

/// <summary>Helper utilities for tests.</summary>
public static class Helpers
{{
    public static string? GetEnv(string key, string? defaultValue = null)
        => Environment.GetEnvironmentVariable(key) ?? defaultValue;

    public static T LoadJsonData<T>(string filepath)
    {{
        var json = File.ReadAllText(filepath);
        return JsonSerializer.Deserialize<T>(json)
            ?? throw new InvalidOperationException($"Failed to deserialize {{filepath}} to {{typeof(T).Name}}");
    }}

    public static string GenerateTimestamp()
        => DateTime.Now.ToString("yyyyMMdd_HHmmss");

    public static string GenerateUniqueEmail(string prefix = "test")
        => $"{{prefix}}_{{GenerateTimestamp()}}@test.com";
}}

public static class WaitHelper
{{
    public static Task WaitForNetworkIdleAsync(Microsoft.Playwright.IPage page, float timeoutMs = 30_000)
        => page.WaitForLoadStateAsync(Microsoft.Playwright.LoadState.NetworkIdle, new() {{ Timeout = timeoutMs }});

    public static Task WaitForUrlChangeAsync(Microsoft.Playwright.IPage page, string initialUrl, float timeoutMs = 30_000)
        => page.WaitForFunctionAsync(
            "url => window.location.href !== url",
            initialUrl,
            new() {{ Timeout = timeoutMs }}
        );
}}
"""
