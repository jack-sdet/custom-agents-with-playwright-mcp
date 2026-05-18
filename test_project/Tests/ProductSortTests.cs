using Microsoft.Playwright;
using Microsoft.Playwright.NUnit;
using NUnit.Framework;
using TestProject.Pages;

namespace TestProject.Tests;

/// <summary>
/// PRODUCT SORT scenario — tests sorting products by name (Z to A).
///
/// Failure mode: SortDropdown in ProductSortPage uses `select.product_sort_typo` (broken class).
/// Real element class on saucedemo inventory page is `select.product_sort_container`.
///
/// Expected: Triage → locator-drift; Healer → AUTO-APPLY `select.product_sort_container` → re-run GREEN.
/// </summary>
[TestFixture]
[Parallelizable(ParallelScope.Self)]
public class ProductSortTests : PageTest
{
    private const string Username = "standard_user";
    private const string Password = "secret_sauce";

    [Test]
    [Category("SelfHealingValidation")]
    public async Task SortByNameDescendingShouldShowTestTShirtLastAsync()
    {
        var page = new ProductSortPage(Page);

        // Login first
        await page.NavigateAsync();
        await page.LoginAsync(Username, Password);
        await Page.WaitForURLAsync("**/inventory.html", new() { Timeout = 10000 });

        // Sort Z-A
        await page.SelectSortOptionAsync("za");

        // After Z-A sort, first product should start with "T" (Test.all" T-Shirt")
        var firstName = await page.GetFirstProductNameAsync();
        Assert.That(firstName, Does.StartWith("Test"), "First product after Z-A sort should start with 'Test'");
    }
}
