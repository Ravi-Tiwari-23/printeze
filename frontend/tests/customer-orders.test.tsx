import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { CustomerOrders } from "../components/account/customer-orders";

describe("customer order tracking", () => {
  it("renders confirmed items, fulfilment text and working detail links", () => {
    const html = renderToStaticMarkup(<CustomerOrders initialOrders={[{ id: "order-1", status: "confirmed", payment_status: "PAID", total: "598.00", items: [{ id: "item-1", product_name: "Campus shirt", quantity: 2 }], fulfilment: [{ id: "job-1", status: "IN_PRODUCTION", product_name: "Campus shirt", quantity: 2 }] }]} />);
    assert.match(html, /Campus shirt/); assert.match(html, /IN PRODUCTION/); assert.match(html, /account\/orders\/order-1/); assert.match(html, /₹598/);
  });
});
