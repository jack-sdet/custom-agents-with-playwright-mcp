using Microsoft.Playwright;

namespace TestProject.Pages;

/// <summary>
/// Page Object for the HEALABLE LOCATOR scenario.
/// Identical to AddToCartPage except UsernameInput uses a CLOSE-TYPO id
/// (`#user-name-old`) instead of the real `#user-name`.
///
/// Expected agent flow:
///   Triage  → category: locator-drift, heal_recommended: true
///   Healer  → suggest_locator_fix finds `#user-name` by similarity → AUTO-APPLIES → re-run GREEN
/// </summary>
public class HealableLocatorPage
{
    public IPage Page { get; }
    public string Url { get; } = "https://www.saucedemo.com/v1/";

    // Login Page Locators
    public ILocator UsernameInput { get; }   // ⚠️ Intentionally broken with realistic typo
    public ILocator PasswordInput { get; }
    public ILocator LoginButton { get; }
    public ILocator LoginLogo { get; }

    public HealableLocatorPage(IPage page)
    {
        Page = page;

        // Realistic locator drift — close enough that suggest_locator_fix will find #user-name
        UsernameInput = page.Locator("#user-name-old");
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
