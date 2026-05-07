using Microsoft.Playwright;

namespace TestProject.Pages;

/// <summary>
/// Page Object for the AMBIGUOUS LOCATOR scenario.
/// UsernameInput uses a generic `input` selector that matches MULTIPLE elements on the
/// saucedemo login page (username, password). This triggers Playwright's strict-mode
/// violation when filling.
///
/// Expected agent flow:
///   Triage  → category: locator-drift (strict mode violation signal)
///   Healer  → suggest_locator_fix returns candidates with auto_apply_safe=false
///             (multiple matches penalty), pauses for manual selection
/// </summary>
public class AmbiguousLocatorPage
{
    public IPage Page { get; }
    public string Url { get; } = "https://www.saucedemo.com/v1/";

    public ILocator UsernameInput { get; }   // ⚠️ Intentionally ambiguous
    public ILocator PasswordInput { get; }
    public ILocator LoginButton { get; }
    public ILocator LoginLogo { get; }

    public AmbiguousLocatorPage(IPage page)
    {
        Page = page;

        // Healed: was ambiguous `input` (3 matches) → unique [data-test="username"]
        UsernameInput = page.Locator("[data-test=\"username\"]");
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
