import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import React from "react";

import AccountPage from "@/app/account/page";
import CustomerLoginPage from "@/app/account/customer/login/page";
import SellerDashboardPage from "@/app/seller/dashboard/page";

describe("account and seller route entry points", () => {
  it("offers distinct customer and seller journeys from the account route", () => {
    const html = renderToStaticMarkup(<AccountPage />);

    assert.match(html, /Customer account/);
    assert.match(html, /Seller portal/);
    assert.match(html, /href="\/account\/customer\/login"/);
    assert.match(html, /href="\/seller\/login"/);
  });

  it("renders usable route content instead of placeholder actions", () => {
    const customerHtml = renderToStaticMarkup(<CustomerLoginPage />);
    const sellerHtml = renderToStaticMarkup(<SellerDashboardPage />);

    assert.match(customerHtml, /Customer sign in/);
    assert.match(customerHtml, /Create customer account/);
    assert.match(sellerHtml, /Seller dashboard/);
    assert.match(sellerHtml, /Sign in to manage your shop/);
  });
});
