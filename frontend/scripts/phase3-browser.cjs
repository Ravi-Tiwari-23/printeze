/* Phase 3 browser verification against local development services. Creates a disposable guest cart. */
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

const base = process.env.E2E_BASE_URL || 'http://localhost:3000';
assert.ok(['localhost', '127.0.0.1'].includes(new URL(base).hostname));
const output = path.resolve(__dirname, '../../.dev/phase3-browser');
const widths = [320, 375, 390, 430, 768, 1024, 1280, 1440, 1920];

async function main() {
  await fs.mkdir(output, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  try {
    for (const width of process.env.PHASE3_FAST === '1' ? [] : widths) {
      await page.setViewportSize({ width, height: width < 500 ? 844 : 900 });
      for (const route of ['/', '/catalogue', '/help', '/seller/login']) {
        const response = await page.goto(`${base}${route}`, { waitUntil: 'networkidle', timeout: 60000 });
        assert.ok(response.status() < 400, `${route}: ${response.status()}`);
        await page.evaluate(() => document.fonts.ready);
        const layout = await page.evaluate(() => ({ viewport: innerWidth, scroll: document.documentElement.scrollWidth }));
        assert.ok(layout.scroll <= layout.viewport + 1, `${route} at ${width}px overflow: ${JSON.stringify(layout)}`);
        if (route === '/' && [390, 768, 1440].includes(width)) await page.screenshot({ path: path.join(output, `home-${width}.png`), fullPage: true });
      }
      console.log(`PASS ${width}px: home, catalogue, help, seller login without horizontal page overflow`);
    }
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(base, { waitUntil: 'networkidle' });
    const menu = page.getByRole('button', { name: 'Toggle navigation' });
    await menu.click();
    assert.equal(await menu.getAttribute('aria-expanded'), 'true');
    await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Catalogue' }).click();
    await page.waitForURL('**/catalogue');
    await page.getByRole('heading', { name: 'Explore the Printezy catalogue' }).waitFor();
    assert.equal(await page.locator('link[rel="canonical"]').getAttribute('href'), `${base}/catalogue`);
    await page.goto(base, { waitUntil: 'networkidle' });
    const supportButtonColor = await page.getByRole('link', { name: 'View support options' }).evaluate(element => getComputedStyle(element).color);
    assert.equal(supportButtonColor, 'rgb(255, 255, 255)', 'The Help call-to-action text must contrast with its coral button');
    const next = page.getByRole('button', { name: 'Next highlight' });
    await next.click();
    await page.getByRole('heading', { name: /Make it personal/ }).waitFor();
    await page.getByRole('button', { name: 'Show highlight 4: An idea is enough.' }).click();
    await page.getByRole('heading', { name: /An idea is enough/ }).waitFor();
    const search = page.getByRole('combobox', { name: 'Search products and categories' });
    await search.fill('mug');
    await page.getByRole('option', { name: /Printed mugs/ }).waitFor();
    await page.getByRole('option', { name: /Printed mugs/ }).click();
    await page.waitForURL('**/personalised-mugs');
    await page.goto(base, { waitUntil: 'networkidle' });
    const liveSearch = page.getByRole('combobox', { name: 'Search products and categories' });
    await liveSearch.fill('custom-t-shirt');
    await page.locator('.search-suggestions').getByText('Demo preview · Not for purchase').first().waitFor();
    await liveSearch.fill('no-such-catalogue-item-xyz');
    await page.getByText('No matching products or categories yet.').waitFor();
    await page.route('**/api/v1/products/?q=*', route => route.fulfill({ status: 503, contentType: 'application/json', body: '{}' }));
    await liveSearch.fill('search-service-outage-xyz');
    await page.getByText('Live product results are unavailable. Collection links may still work.').waitFor();
    await page.unroute('**/api/v1/products/?q=*');
    await page.getByRole('button', { name: 'Clear search' }).click();
    assert.equal(await liveSearch.inputValue(), '');
    await liveSearch.fill('mug');
    await page.getByRole('option', { name: /Printed mugs/ }).waitFor();
    await liveSearch.press('ArrowDown');
    await liveSearch.press('Enter');
    await page.waitForURL('**/personalised-mugs');
    await page.goto(`${base}/help`, { waitUntil: 'networkidle' });
    await page.getByText('Where is my order?').click();
    await page.getByRole('button', { name: 'No, I need more help' }).click();
    await page.getByRole('heading', { name: 'Need more help?' }).waitFor();
    await page.getByRole('button', { name: 'Help & Support' }).click();
    await page.getByRole('dialog', { name: 'Help choices' }).waitFor();
    await page.getByRole('button', { name: 'Close help' }).click();
    await page.route('**/api/v1/support/guest/tickets', route => route.request().method() === 'POST' ? route.fulfill({ status: 503, contentType: 'application/json', body: '{}' }) : route.continue());
    await page.getByRole('textbox', { name: 'Describe the problem' }).fill('The order needs a corrected delivery address.');
    await page.getByRole('textbox', { name: 'Email' }).fill('buyer@example.com');
    await page.getByRole('button', { name: 'Contact support' }).click();
    await page.getByText('Your details remain in this form. No ticket was created.').waitFor();
    await page.unroute('**/api/v1/support/guest/tickets');
    await page.route('**/api/v1/account/profile', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ id: 'browser-user', role: 'CUSTOMER', full_name: 'Ada Example', email: 'ada@example.test', email_verified: true, mobile: null }) }));
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(base, { waitUntil: 'networkidle' });
    await page.getByRole('button', { name: 'Hi, Ada' }).waitFor();
    await page.getByRole('button', { name: 'Hi, Ada' }).click();
    await page.getByRole('navigation', { name: 'Customer account' }).getByRole('link', { name: 'Saved designs' }).waitFor();
    await page.keyboard.press('Escape');
    assert.equal(await page.getByRole('navigation', { name: 'Customer account' }).count(), 0, 'Escape closes the account menu');
    await page.getByRole('button', { name: 'Hi, Ada' }).click();
    await page.getByRole('heading', { name: 'Your Ideas. Our Print.' }).click();
    assert.equal(await page.getByRole('navigation', { name: 'Customer account' }).count(), 0, 'Outside click closes the account menu');
    const apiProduct = await (await page.request.get(`${base}/api/v1/products/?page_size=100`)).json();
    const demo = apiProduct.items.find(item => item.is_demo);
    assert.ok(demo, 'The seeded development catalogue must include a demo fixture');
    {
      await page.goto(`${base}/products/${demo.slug}`, { waitUntil: 'networkidle' });
      await page.getByText('Demo preview', { exact: true }).first().waitFor();
      assert.equal(await page.getByRole('link', { name: 'Customise this product' }).count(), 0);
      assert.equal(await page.locator('meta[name="robots"]').getAttribute('content'), 'noindex, nofollow');
      const structured = await page.locator('script[type="application/ld+json"]').allTextContents();
      assert.ok(structured.every(text => !text.includes('"@type":"Product"')));
      const cart = await (await page.request.post(`${base}/api/v1/carts`)).json();
      const denied = await page.request.post(`${base}/api/v1/cart/items`, { headers: { 'X-Cart-Token': cart.token }, data: { product_id: demo.id, quantity: 1 } });
      assert.equal(denied.status(), 409, 'Demo cart mutations must be rejected by the API');
    }
    assert.deepEqual(errors, [], 'No browser runtime or hydration errors');
    console.log('PASS menu, catalogue, hero controls, search, FAQ escalation, support drawer, customer header and demo purchase guard');
  } finally { await browser.close(); }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
