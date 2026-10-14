import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import React from "react";

import AccountPage from "@/app/account/page";
import CustomerLoginPage from "@/app/account/customer/login/page";
import SellerDashboardPage from "@/app/seller/dashboard/page";
import {SiteFooter} from "@/components/site-footer";

describe("account and seller route entry points", () => {
  it("keeps the account route customer-only and seller access in the footer", () => {
    const html = renderToStaticMarkup(<AccountPage />);

    assert.match(html, /Welcome to Printezy/);
    assert.match(html, /href="\/account\/login"/);
    assert.match(html, /href="\/account\/register"/);
    assert.doesNotMatch(html, /Seller portal|Notifications|Choose how you use/);
    assert.doesNotMatch(html, /href="\/seller\/login"/);
    const footer = renderToStaticMarkup(<SiteFooter />);
    assert.match(footer, /href="\/seller\/login"/);
    assert.match(footer, /Seller login/);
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
