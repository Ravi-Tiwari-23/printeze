import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import React from "react";

import { CategorySelector } from "@/components/seller/category-selector";
import { SellerApprovals } from "@/components/admin/seller-approvals";

describe("seller categories and approval", () => {
  it("shows category hierarchy and selected status", () => {
    const html = renderToStaticMarkup(<CategorySelector categories={[{slug:"t-shirts",name:"T-shirts",parent_name:"Apparel",status:"APPROVED"}]} />);
    assert.match(html, /Apparel/);
    assert.match(html, /T-shirts/);
    assert.match(html, /Approved/);
    assert.match(html, /Request additional categories/);
  });

  it("shows admin approval facts and actions", () => {
    const html = renderToStaticMarkup(<SellerApprovals sellers={[{id:"s1",shop_name:"Campus Prints",owner_name:"Asha",email_verified:true,status:"PENDING_APPROVAL",categories:["T-shirts"]}]} />);
    assert.match(html, /Campus Prints/);
    assert.match(html, /Email verified/);
    assert.match(html, /Approve/);
    assert.match(html, /Reject/);
  });
});
