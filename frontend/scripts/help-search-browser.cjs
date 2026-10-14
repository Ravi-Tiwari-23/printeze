const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const base = process.env.STOREFRONT_URL || "http://127.0.0.1:3001";
const screenshotDir = process.env.SCREENSHOT_DIR;

async function main() {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    await page.goto(`${base}/help`, { waitUntil: "domcontentloaded" });
    for (const category of ["Orders & Delivery", "Customization & Design", "Payments", "Refunds & Replacement", "Bulk Orders", "Account & Login", "Product & Printing Quality"]) {
      assert.equal(await page.getByRole("heading", { name: category }).count(), 1);
    }
    await page.getByText("My order is delayed.", { exact: true }).click();
    await page.getByRole("button", { name: "No, I need more help" }).click();
    assert.equal(await page.getByRole("heading", { name: "Need more help?" }).count(), 1);
    assert.equal(await page.getByLabel("Order number (optional)").count(), 1);
    await page.getByRole("button", { name: "Help & Support" }).click();
    assert.equal(await page.getByRole("dialog", { name: "Help choices" }).count(), 1);
    await page.keyboard.press("Escape");
    assert.equal(await page.getByRole("dialog", { name: "Help choices" }).count(), 0);

    await page.goto(`${base}/shop`, { waitUntil: "domcontentloaded" });
    let fail = true;
    const response = await page.request.get(`${base}/api/v1/products/?q=tshirt&page_size=24`);
    assert.equal(response.status(), 200);
    const matching = await response.json();
    assert.ok(matching.total > 0, "local real catalogue must contain T-shirts");
    await page.route("**/api/v1/products/**", route => fail
      ? route.fulfill({ status: 503, contentType: "application/json", body: "{}" })
      : route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(matching) }));
    await page.getByRole("main").getByLabel("Search products").fill("tshirt");
    await page.getByText("Products couldn't be loaded.").waitFor();
    assert.equal(await page.getByText("Showing 0 products").count(), 0);
    fail = false;
    await page.getByRole("button", { name: "Try again" }).click();
    await page.getByText(`Showing ${matching.total} products`).waitFor();
    assert.ok(await page.locator(".product-card").count() > 0);
    await page.unrouteAll();
    await page.getByRole("main").getByLabel("Search products").fill("nonsense-query-zzzz");
    try { await page.getByRole("heading", { name: "No products found" }).waitFor({timeout:10000}); }
    catch (error) { console.error("Shop state after empty query:", (await page.locator("main").innerText()).slice(0,1000)); throw error; }
    assert.equal(await page.getByRole("navigation", { name: "Catalogue pagination" }).count(), 0);

    const routes = ["/shop", "/help", "/account", "/support/chat", "/seller/login", "/personalised-mugs"];
    const widths = [320, 375, 390, 430, 768, 1024, 1280, 1440, 1920];
    if (screenshotDir) fs.mkdirSync(screenshotDir, { recursive: true });
    for (const width of widths) {
      await page.setViewportSize({ width, height: 900 });
      for (const route of routes) {
        await page.goto(`${base}${route}`, { waitUntil: "domcontentloaded" });
        const overflow = await page.evaluate(() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - window.innerWidth);
        assert.ok(overflow <= 1, `${route} overflows by ${overflow}px at ${width}px`);
        if (screenshotDir && [390,768,1440].includes(width) && ["/shop","/help","/account"].includes(route)) {
          await page.screenshot({ path: path.join(screenshotDir, `${route.slice(1)}-${width}.png`), fullPage: true });
        }
      }
    }
    console.log(`UX browser checks passed: FAQs, escalation, launcher, search error/retry/empty, ${routes.length} routes at ${widths.length} widths`);
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
