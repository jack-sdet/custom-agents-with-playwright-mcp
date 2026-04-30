using Microsoft.Playwright;
using Microsoft.Playwright.NUnit;
using NUnit.Framework;
using TestProject.Pages;

namespace TestProject.Tests;

/// <summary>
/// AMBIGUOUS LOCATOR scenario — tests the manual-confirmation path.
///
/// Failure mode: UsernameInput is `input` (matches multiple elements).
/// Playwright throws a strict-mode violation.
///
/// Expected: Triage → locator-drift; Healer → presents top 3 candidates, PAUSES for human pick
/// (auto_apply_safe=false because match_count > 1).
/// </summary>
[TestFixture]
[Parallelizable(ParallelScope.Self)]
public class AmbiguousLocatorTests : PageTest
{
    private const string Username = "standard_user";
    private const string Password = "secret_sauce";

    [Test]
    [Category("SelfHealingValidation")]
    public async Task LoginShouldSucceedAsync()
    {
        var page = new AmbiguousLocatorPage(Page);

        await page.NavigateAsync();
        await page.EnterUsernameAsync(Username);   // ← throws strict-mode violation here
        await page.EnterPasswordAsync(Password);
        await page.ClickLoginAsync();

        await Page.WaitForURLAsync("**/inventory.html", new() { Timeout = 10000 });
    }
}
