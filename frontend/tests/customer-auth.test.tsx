import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import React from "react";

import { CustomerAuth } from "@/components/account/customer-auth";

describe("customer authentication", () => {
  it("asks only for the required simple registration fields", () => {
    const html = renderToStaticMarkup(<CustomerAuth mode="register" />);

    assert.match(html, /Full name/);
    assert.match(html, /Email address/);
    assert.match(html, /Mobile number \(optional\)/);
    assert.match(html, /Password/);
    assert.match(html, /Confirm password/);
    assert.match(html, /Terms and Conditions/);
    assert.doesNotMatch(html, /GST/);
    assert.doesNotMatch(html, /Business address/);
  });

  it("links a signed-in customer to account features", () => {
    const html = renderToStaticMarkup(<CustomerAuth mode="dashboard" />);

    assert.match(html, /Profile details/);
    assert.match(html, /Saved addresses/);
    assert.match(html, /My orders/);
    assert.match(html, /My custom designs/);
    assert.match(html, /Wishlist/);
    assert.match(html, /Order tracking/);
    assert.match(html, /Change password/);
    assert.match(html, /Logout/);
  });
});
