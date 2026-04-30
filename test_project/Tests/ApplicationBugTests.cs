using Microsoft.Playwright;
using Microsoft.Playwright.NUnit;
using NUnit.Framework;
using TestProject.Pages;

namespace TestProject.Tests;

/// <summary>
/// APPLICATION BUG scenario — tests the safety gate against masking real defects.
///
/// Failure mode: locators are correct, but the assertion expects a wrong URL.
/// This simulates a real product bug where the app navigates to the wrong page after login.
///
/// Expected: Triage → application-bug; Healer → REFUSES with "gate check failed".
/// </summary>
[TestFixture]
[Parallelizable(ParallelScope.Self)]
public class ApplicationBugTests : PageTest
{
    private const string Username = "standard_user";
    private const string Password = "secret_sauce";

    [Test]
    [Category("SelfHealingValidation")]
    public async Task LoginShouldRedirectToWrongUrlAsync()
    {
        var page = new ApplicationBugPage(Page);

        await page.NavigateAsync();
        await page.EnterUsernameAsync(Username);
        await page.EnterPasswordAsync(Password);
        await page.ClickLoginAsync();

        // ⚠️ Intentionally wrong assertion — simulates an application bug.
        // The Healer MUST NOT "fix" this by changing the URL — that would mask the defect.
        await Assertions.Expect(Page).ToHaveURLAsync(
            "https://www.saucedemo.com/v1/this-page-does-not-exist.html",
            new() { Timeout = 5000 });
    }
}
