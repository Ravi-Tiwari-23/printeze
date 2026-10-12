import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { CheckoutFlow } from "../components/checkout-flow";

describe("secure checkout", () => {
  it("starts with an authenticated claimed-cart loading state", () => {
    const html = renderToStaticMarkup(<CheckoutFlow />);
    assert.match(html, /Checking your cart and prices/);
  });
});
