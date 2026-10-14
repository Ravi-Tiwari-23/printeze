import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { SiteFooter } from "../components/site-footer";
import robots from "../app/robots";
import sitemap from "../app/sitemap";

describe("Printezy.shop brand", () => {
  it("renders the accessible gift logo, exact wordmark and help route", () => {
    const html = renderToStaticMarkup(<SiteFooter />);

    assert.match(html, /aria-label="Printezy\.shop"/);
    assert.match(html, /data-brand-mark="gift"/);
    assert.match(html, /Printezy<span[^>]*>\.shop<\/span>/);
    assert.match(html, /href="\/help">Contact Us/);
    assert.match(html, /href="\/privacy-policy"/);
  });

  it("defaults crawler URLs to the approved shop domain", async (t) => {
    const originalSiteUrl = process.env.NEXT_PUBLIC_SITE_URL;
    delete process.env.NEXT_PUBLIC_SITE_URL;
    t.after(() => {
      if (originalSiteUrl === undefined) delete process.env.NEXT_PUBLIC_SITE_URL;
      else process.env.NEXT_PUBLIC_SITE_URL = originalSiteUrl;
    });
    // Keep crawler unit tests independent of the live deployment catalogue.
    t.mock.method(globalThis, "fetch", async () => Response.json({ items: [], total: 0, page: 1, page_size: 24 }));
    const robotsConfig = robots();
    const sitemapEntries = await sitemap();

    assert.equal(robotsConfig.sitemap, "https://printezy.shop/sitemap.xml");
    assert.equal(sitemapEntries[0]?.url, "https://printezy.shop");
    assert.ok(sitemapEntries.every((entry) => entry.url.startsWith("https://printezy.shop")));
  });

  it("uses the configured deployment origin for crawler URLs", async (t) => {
    const originalSiteUrl = process.env.NEXT_PUBLIC_SITE_URL;
    process.env.NEXT_PUBLIC_SITE_URL = "https://preview.example.com";
    t.after(() => {
      if (originalSiteUrl === undefined) delete process.env.NEXT_PUBLIC_SITE_URL;
      else process.env.NEXT_PUBLIC_SITE_URL = originalSiteUrl;
    });
    t.mock.method(globalThis, "fetch", async () => Response.json({ items: [], total: 0, page: 1, page_size: 24 }));

    assert.equal(robots().sitemap, "https://preview.example.com/sitemap.xml");
    const sitemapEntries = await sitemap();
    assert.equal(sitemapEntries[0]?.url, "https://preview.example.com");
    assert.ok(sitemapEntries.every((entry) => entry.url.startsWith("https://preview.example.com/") || entry.url === "https://preview.example.com"));
  });
});
