import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { PrintAreaEditor } from "../components/seller/print-area-editor";

describe("print area editor", () => {
  it("shows preview bounds and real production dimensions", () => {
    const html = renderToStaticMarkup(<PrintAreaEditor areas={[{ name: "Chest", code: "chest", view: "Front", position: { left: .25, top: .2, width: .5, height: .4 }, physical_width: 280, physical_height: 320, unit: "mm", target_dpi: 300, bleed: 3, safe_margin: 5 }]} />);
    assert.match(html, /left:25%/);
    assert.match(html, /280 × 320 mm/);
    assert.match(html, /300 DPI/);
    assert.match(html, /Edit numeric bounds/);
  });
});
