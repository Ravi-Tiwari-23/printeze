import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import React from "react";

import { SellerAuth } from "@/components/seller/seller-auth";

describe("seller authentication", () => {
  it("renders the complete seller registration without requiring GST", () => {
    const html = renderToStaticMarkup(<SellerAuth mode="register" />);

    for (const label of [
      "Owner / full name", "Email address", "Mobile number", "Shop name",
      "Shop description", "Shop address", "City", "State", "PIN code",
      "Years of experience", "Business type", "Product categories",
    ]) assert.match(html, new RegExp(label));
    assert.match(html, /GSTIN \(optional\)/);
    assert.match(html, /Seller Agreement/);
    assert.match(html, /Less than 1 year/);
    assert.match(html, /3–5 years/);
  });

  it("keeps seller login visibly separate from customer login", () => {
    const html = renderToStaticMarkup(<SellerAuth mode="login" />);

    assert.match(html, /Seller sign in/);
    assert.match(html, /Register your print business/);
    assert.doesNotMatch(html, /Customer sign in/);
  });
});
