import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { SiteFooter } from "../components/site-footer";
import robots from "../app/robots";
import sitemap from "../app/sitemap";

describe("Printezy.shop brand", () => {
  it("renders the accessible gift logo, exact wordmark and support address", () => {
    const html = renderToStaticMarkup(<SiteFooter />);

    assert.match(html, /aria-label="Printezy\.shop"/);
    assert.match(html, /data-brand-mark="gift"/);
    assert.match(html, /Printezy<span[^>]*>\.shop<\/span>/);
    assert.match(html, /mailto:support@printezy\.shop/);
  });

  it("defaults crawler URLs to the approved shop domain", async () => {
    const robotsConfig = robots();
    const sitemapEntries = await sitemap();

    assert.equal(robotsConfig.sitemap, "https://printezy.shop/sitemap.xml");
    assert.equal(sitemapEntries[0]?.url, "https://printezy.shop");
    assert.ok(sitemapEntries.every((entry) => entry.url.startsWith("https://printezy.shop")));
  });
});
