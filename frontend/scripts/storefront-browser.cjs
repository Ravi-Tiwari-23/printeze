/* Live API/browser regression checks. Run against local development services only. */
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');
const base = process.env.E2E_BASE_URL || 'http://localhost:3000';
const api = process.env.E2E_API_URL || 'http://localhost:8000/api/v1';
for (const url of [base,api]) assert.ok(['localhost','127.0.0.1'].includes(new URL(url).hostname), 'Browser mutation tests require local development services');
const output = path.resolve(__dirname, '../../.dev/browser');
const widths = [320, 360, 375, 390, 430, 768, 820, 1024, 1280, 1440, 1920];

async function main() {
  await fs.mkdir(output, { recursive: true });
  const browser = await chromium.launch({ headless: true, channel:process.env.E2E_BROWSER_CHANNEL });
  const context = await browser.newContext({ viewport: { width: 1440, height: 1024 } });
  const page = await context.newPage();
  const runtimeErrors = [], networkFailures = [], serverErrors = [], consoleErrors = [];
  const pendingRequests = new Set();
  page.on('request', request => pendingRequests.add(request));
  page.on('requestfinished', request => pendingRequests.delete(request));
  page.on('pageerror', error => runtimeErrors.push(error.message));
  page.on('requestfailed', request => {
    pendingRequests.delete(request);
    if (!request.failure()?.errorText.includes('ERR_ABORTED')) networkFailures.push(`${request.url()}: ${request.failure()?.errorText}`);
  });
  page.on('response', response => { if (response.status() >= 400 && ![401,403].includes(response.status())) serverErrors.push(`${response.status()} ${response.url()}`); });
  page.on('console', message => { if (message.type() === 'error' && !/Failed to load resource:.*(401|403)/.test(message.text())) consoleErrors.push(message.text()); });
  async function open(route) {
    const response = await page.goto(`${base}${route}`, { waitUntil: 'domcontentloaded', timeout: 60000 });
    assert.ok(response.status() < 400, `${route}: HTTP ${response.status()}`);
    await page.locator('main').waitFor();
  }
  async function checkLayout(label) {
    await page.evaluate(() => document.fonts.ready);
    await page.waitForFunction(() => [...document.querySelectorAll('main img')].filter(img => {const r=img.getBoundingClientRect();return r.top<innerHeight && r.bottom>0;}).every(img => img.complete));
    const result = await page.evaluate(() => ({
      width: innerWidth, scroll: document.documentElement.scrollWidth,
      broken: [...document.querySelectorAll('main img')].filter(img => img.complete && !img.naturalWidth).map(img => img.src),
      overflow: [...document.querySelectorAll('main *,header *')].filter(el => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1) && !el.closest('.category-shortcuts,.nav-category-inner,.gallery-views,.marketplace-thumbs,.admin-table-scroll');
      }).slice(0, 8).map(el => `${el.tagName}.${el.className}`),
    }));
    assert.ok(result.scroll <= result.width + 1, `${label} page overflow: ${JSON.stringify(result)}`);
    assert.deepEqual(result.broken, [], `${label} broken images`);
    console.log(`PASS ${label}: ${result.width}px, no page overflow or broken images`);
  }
  try {
    for (const width of widths) {
      await page.setViewportSize({ width, height: width <= 520 ? 844 : 1024 });
      await open('/');
      await checkLayout(`home-${width}`);
      assert.equal(await page.locator('.reference-products .product-card').count(), 6);
      const columns = await page.locator('.reference-products').evaluate(el => getComputedStyle(el).gridTemplateColumns.split(' ').length);
      assert.equal(columns, width > 1100 ? 6 : width <= 520 ? 2 : 3);
      assert.ok(await page.getByRole('button', { name: 'Search', exact: true }).first().isVisible());
      if ([1440, 768, 390].includes(width)) {
        await page.screenshot({ path: path.join(output, `home-${width}.png`), fullPage: true });
        await page.screenshot({ path: path.join(output, `viewport-${width}.png`) });
      }
    }
    await page.setViewportSize({ width: 390, height: 844 });
    const navigationTargets=await page.locator('header a,footer a').evaluateAll(links=>[...new Set(links.map(link=>link.getAttribute('href')).filter(href=>href?.startsWith('/')).map(href=>href.split('#')[0]))]);
    for(const href of navigationTargets) { const response=await page.request.get(`${base}${href}`); assert.ok(response.status()<400,`Broken navigation target ${href}: ${response.status()}`); }
    await open('/');
    const menu = page.getByRole('button', { name: 'Toggle navigation' });
    await menu.click();
    assert.equal(await menu.getAttribute('aria-expanded'), 'true');
    await page.keyboard.press('Escape');
    assert.equal(await menu.getAttribute('aria-expanded'), 'false');
    await menu.click();
    await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'Mugs', exact: true }).click();
    await page.waitForURL('**/personalised-mugs');
    assert.equal(await menu.getAttribute('aria-expanded'), 'false');
    await page.getByRole('link', {name:'Printezy.shop',exact:true}).first().click();
    await page.waitForURL(base+'/');
    await page.getByRole('textbox', { name: 'Search products' }).fill('mug');
    await page.getByRole('button', { name: 'Search', exact: true }).first().click();
    await page.waitForURL('**/shop?q=mug');
    await page.locator('.catalog-count').filter({ hasNotText: 'Loading' }).waitFor();
    assert.ok(await page.locator('.product-card').count() > 0);
    const searchResponse = await page.request.get(`${api}/products/?q=mug&page_size=24&sort=recommended`);
    const expectedNames = (await searchResponse.json()).items.map(product => product.name);
    await page.waitForFunction(names => JSON.stringify([...document.querySelectorAll('.product-card h3')].map(el => el.textContent)) === JSON.stringify(names), expectedNames);
    await page.getByRole('textbox', { name: 'Search products' }).fill('shirt');
    await page.getByRole('button', { name: 'Search', exact: true }).first().click();
    await page.waitForURL('**/shop?q=shirt');
    await page.waitForFunction(() => [...document.querySelectorAll('.product-card h3')].some(el => /Shirt/.test(el.textContent)));
    await page.getByRole('textbox', { name: 'Search products' }).fill('zz-no-catalogue-match-qa');
    await page.getByRole('button', { name: 'Search', exact: true }).first().click();
    await page.waitForURL('**/shop?q=zz-no-catalogue-match-qa');
    await page.getByText('No products found for these filters.', {exact:true}).waitFor();
    await open('/');
    const categoryHref = await page.locator('.category-shortcuts a').first().getAttribute('href');
    await page.locator('.category-shortcuts a').first().click();
    await page.waitForURL(`**${categoryHref}`);
    await page.locator('main h1').first().waitFor();
    await open('/');
    const card = page.locator('.reference-products .product-card').first();
    const productHref = await card.locator('.product-photo').getAttribute('href');
    const productName = await card.locator('h3').textContent();
    const save = card.getByRole('button', { name: `Save ${productName}` });
    await save.click();
    await page.waitForFunction(() => document.querySelector('.reference-products .wish-button')?.getAttribute('aria-pressed') === 'true');
    await page.getByRole('link', { name: 'Wishlist, 1 items', exact: true }).click();
    await page.waitForURL('**/wishlist');
    await page.getByRole('heading', { name: productName, exact: true }).waitFor();
    await page.locator('.product-photo').first().click();
    await page.waitForURL(`**${productHref}`);
    await page.getByRole('heading', { name: productName, exact: true }).first().waitFor();
    const zoom = page.getByRole('button', { name: 'Toggle image zoom' });
    await zoom.click();
    assert.equal(await zoom.getAttribute('aria-pressed'), 'true');
    const thumbs = page.locator('.marketplace-thumbs button');
    if (await thumbs.count() > 1) { await thumbs.nth(1).click(); assert.equal(await thumbs.nth(1).getAttribute('aria-pressed'), 'true'); }
    const productVariant = page.getByLabel('Choose colour / size');
    let selectedVariant;
    if (await productVariant.count()) { await productVariant.selectOption({index: Math.min(1, await productVariant.locator('option').count()-1)}); selectedVariant=await productVariant.inputValue(); }
    const studioHref = await page.getByRole('link', { name: 'Customise this product', exact: true }).getAttribute('href');
    // The existing saved-design studio requires a customer session.
    const testEmail = `storefront-qa-${Date.now()}@example.com`;
    const testPassword = 'BrowserQA2026!Secure';
    await open('/account/register');
    await page.getByLabel('Full name').fill('Storefront Browser QA');
    await page.getByLabel('Email address').fill(testEmail);
    await page.getByLabel('Password', { exact: true }).fill(testPassword);
    await page.getByLabel('Confirm password').fill(testPassword);
    await page.getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Create account', exact: true }).click();
    await page.waitForURL('**/account/dashboard');
    await page.getByRole('heading', {name:'Welcome, Storefront Browser QA'}).waitFor();
    await page.getByRole('link', {name:'Wishlist, 1 items',exact:true}).waitFor();
    await open(productHref);
    if (selectedVariant) await page.getByLabel('Choose colour / size').selectOption(selectedVariant);
    await page.getByRole('link', { name: 'Customise this product', exact: true }).click();
    await page.waitForURL(`**${studioHref}`);
    if (selectedVariant) assert.equal(await page.getByLabel('Variant', {exact:true}).inputValue(), selectedVariant);
    await page.getByRole('button', { name: 'Add text', exact: true }).click();
    await page.getByLabel('Text', {exact:true}).fill('Browser QA');
    await page.getByRole('button', { name: 'Add design to cart', exact: true }).click();
    await page.getByText('Saved design added to your cart.', {exact:true}).waitFor();
    await page.getByRole('link', { name: 'Shopping cart, 1 items', exact: true }).click();
    await page.waitForURL('**/cart');
    await page.locator('.cart-item').waitFor();
    await page.getByRole('button', { name: 'Increase quantity' }).click();
    await page.getByRole('link', { name: 'Shopping cart, 2 items', exact: true }).waitFor();
    await checkLayout('cart-mobile');
    await page.getByRole('button', { name: 'Decrease quantity' }).click();
    await page.getByRole('link', { name: 'Shopping cart, 1 items', exact: true }).waitFor();
    await page.getByRole('link', {name:'Continue to checkout',exact:true}).click();
    await page.waitForURL('**/checkout');
    await page.getByRole('alert').filter({hasText:'Verify your email before checkout'}).waitFor();
    await open('/cart');
    await page.getByRole('button', { name: `Remove ${productName}`, exact: true }).click();
    await page.getByRole('link', { name: 'Shopping cart, 0 items', exact: true }).waitFor();
    await open('/wishlist');
    await page.getByRole('button', {name:`Save ${productName}`,exact:true}).click();
    await page.getByRole('link', {name:'Wishlist, 0 items',exact:true}).waitFor();
    console.log('PASS mobile menu, search, category, product routing/gallery, wishlist and cart mutations');

    await open('/account/dashboard');
    await page.getByRole('button', {name:'Sign out',exact:true}).click();
    await page.waitForURL('**/account/login');
    await page.getByLabel('Email address').fill(testEmail);
    await page.getByLabel('Password', {exact:true}).fill(testPassword);
    await page.getByRole('button', {name:'Sign in',exact:true}).click();
    await page.waitForURL('**/account/dashboard');
    await page.getByRole('heading', {name:'Welcome, Storefront Browser QA'}).waitFor();
    await page.getByRole('button', {name:'Sign out',exact:true}).click();
    await page.waitForURL('**/account/login');
    console.log('PASS registration, successful login/logout, guest wishlist merge and checkout verification gate');

    const routes = ['/shop', '/custom-t-shirts', '/personalised-mugs', '/custom-caps', '/id-card-printing', '/category/marketing-print', '/category/stickers', '/magazine-printing', '/personalised-gifts', '/products/custom-mug', '/products/custom-mug/customize', '/wishlist', '/cart', '/account', '/account/login', '/account/register', '/account/dashboard', '/account/orders', '/checkout', '/help', '/support/chat', '/bulk', '/quotes/new', '/seller/login', '/seller/register', '/seller/dashboard'];
    for (const width of [1440, 768, 390]) {
      await page.setViewportSize({ width, height: width === 390 ? 844 : 1024 });
      for (const route of routes) {
        await open(route);
        await checkLayout(`${route}-${width}`);
        await page.screenshot({ path: path.join(output, `${route.replaceAll('/', '_')}-${width}.png`), fullPage: true });
      }
    }
    await open('/account/login');
    await page.getByRole('button', { name: 'Sign in', exact: true }).click();
    assert.equal(await page.getByLabel('Email address').evaluate(el => el.validity.valueMissing), true);
    await page.getByLabel('Email address').fill('browser-qa-invalid@example.com');
    await page.getByLabel('Password', { exact: true }).fill('InvalidPassword123!');
    await page.getByRole('button', { name: 'Sign in', exact: true }).click();
    await page.getByRole('alert').filter({hasText:'Email or password is incorrect'}).waitFor();
    assert.ok(await page.getByRole('button', { name: 'Sign in', exact: true }).isEnabled());
    assert.deepEqual(runtimeErrors, [], 'Browser runtime/hydration errors');
    assert.deepEqual(networkFailures, [], 'Failed network requests');
    assert.deepEqual(serverErrors, [], 'Server errors');
    assert.deepEqual(consoleErrors, [], 'Unexpected browser console errors');
    console.log('PASS auth validation/error handling; no runtime, hydration, network or server errors');
    await fs.writeFile(path.join(output, 'results.json'), JSON.stringify({ widths, routes, runtimeErrors, networkFailures, serverErrors, consoleErrors }, null, 2));
  } catch (error) {
    console.error('FAILED URL', page.url(), 'Alerts:', await page.getByRole('alert').allTextContents(), 'Pending requests:', [...pendingRequests].map(request=>request.url()));
    await page.screenshot({path:path.join(output,'failure.png'),fullPage:true}).catch(()=>{});
    throw error;
  } finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
