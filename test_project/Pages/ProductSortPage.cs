using Microsoft.Playwright;

namespace TestProject.Pages;

/// <summary>
/// Page Object for the PRODUCT SORT scenario.
/// SortDropdown uses a BROKEN class selector (`select.product_sort_typo`)
/// instead of the real `select.product_sort_container`.
///
/// Expected agent flow:
///   Triage  → category: locator-drift, heal_recommended: true
///   Healer  → inspect_elements finds `select.product_sort_container` → AUTO-APPLIES → re-run GREEN
/// </summary>
public class ProductSortPage
{
    public IPage Page { get; }
    public string Url { get; } = "https://www.saucedemo.com/v1/inventory.html";

    // Login Page Locators (for setup)
    public ILocator UsernameInput { get; }
    public ILocator PasswordInput { get; }
    public ILocator LoginButton { get; }

    // Inventory Page Locators
    public ILocator SortDropdown { get; }
    public ILocator FirstProductName { get; }

    public ProductSortPage(IPage page)
    {
        Page = page;

        // Login locators (correct)
        UsernameInput = page.Locator("#user-name");
        PasswordInput = page.Locator("#password");
        LoginButton = page.Locator("#login-button");

        // Inventory locators
        SortDropdown = page.Locator("select.product_sort_container");
        FirstProductName = page.Locator("div.inventory_item_name").First;
    }

    public Task NavigateAsync() => Page.GotoAsync("https://www.saucedemo.com/v1/");
    public async Task LoginAsync(string username, string password)
    {
        await UsernameInput.FillAsync(username);
        await PasswordInput.FillAsync(password);
        await LoginButton.ClickAsync();
    }

    public Task SelectSortOptionAsync(string value) => SortDropdown.SelectOptionAsync(value);
    public Task<string?> GetFirstProductNameAsync() => FirstProductName.TextContentAsync();
}
