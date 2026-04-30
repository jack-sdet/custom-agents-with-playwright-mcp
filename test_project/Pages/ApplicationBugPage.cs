using Microsoft.Playwright;

namespace TestProject.Pages;

/// <summary>
/// Page Object for the APPLICATION BUG scenario.
/// All locators are CORRECT — the failure comes from a bad assertion in the test, not from drift.
///
/// Expected agent flow:
///   Triage  → category: application-bug, heal_recommended: false
///   Healer  → REFUSES (gate check fails) — agent must not auto-fix assertion failures
/// </summary>
public class ApplicationBugPage
{
    public IPage Page { get; }
    public string Url { get; } = "https://www.saucedemo.com/v1/";

    public ILocator UsernameInput { get; }
    public ILocator PasswordInput { get; }
    public ILocator LoginButton { get; }
    public ILocator LoginLogo { get; }

    public ApplicationBugPage(IPage page)
    {
        Page = page;

        // All locators valid — no drift
        UsernameInput = page.Locator("#user-name");
        PasswordInput = page.Locator("#password");
        LoginButton = page.Locator("#login-button");
        LoginLogo = page.Locator(".login_logo");
    }

    public Task NavigateAsync() => Page.GotoAsync(Url);
    public Task<bool> IsLoginPageDisplayedAsync() => LoginLogo.IsVisibleAsync();
    public Task EnterUsernameAsync(string username) => UsernameInput.FillAsync(username);
    public Task EnterPasswordAsync(string password) => PasswordInput.FillAsync(password);
    public Task ClickLoginAsync() => LoginButton.ClickAsync();
}
