using Microsoft.Playwright;
using Microsoft.Playwright.NUnit;
using NUnit.Framework;
using TestProject.Pages;

namespace TestProject.Tests;

/// <summary>
/// HEALABLE LOCATOR scenario — tests the happy path of the self-healing pipeline.
///
/// Failure mode: UsernameInput in HealableLocatorPage is `#user-name-old` (typo).
/// Real element id on saucedemo is `#user-name`.
///
/// Expected: Triage → locator-drift; Healer → AUTO-APPLY `#user-name` → re-run GREEN.
/// </summary>
[TestFixture]
[Parallelizable(ParallelScope.Self)]
public class HealableLocatorTests : PageTest
{
    private const string Username = "standard_user";
    private const string Password = "secret_sauce";

    [Test]
    [Category("SelfHealingValidation")]
    public async Task LoginShouldSucceedAsync()
    {
        var page = new HealableLocatorPage(Page);

        await page.NavigateAsync();
        Assert.That(await page.IsLoginPageDisplayedAsync(), Is.True, "Login page should be displayed");

        await page.EnterUsernameAsync(Username);
        await page.EnterPasswordAsync(Password);
        await page.ClickLoginAsync();

        await Page.WaitForURLAsync("**/inventory.html", new() { Timeout = 10000 });
        Assert.That(Page.Url, Does.Contain("inventory.html"), "Should be on inventory page after login");
    }
}
