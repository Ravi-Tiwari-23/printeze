import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { SavedDesigns } from "../components/account/saved-designs";

describe("saved designs", () => {
  it("links saved versions back to the matching product editor", () => {
    const html = renderToStaticMarkup(<SavedDesigns designs={[{ id: "d1", name: "Team launch", product_slug: "team-shirt", version: 3 }]} />);
    assert.match(html, /Team launch/);
    assert.match(html, /Version 3/);
    assert.match(html, /products\/team-shirt\/customize\?design=d1/);
  });
});
