import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { renderToStaticMarkup } from "react-dom/server";
import { NotificationCenter } from "../components/notification-center";

describe("order notifications", () => {
  it("renders unread counts, authenticated links and message content", () => {
    const html = renderToStaticMarkup(<NotificationCenter initialItems={[{ id: "notice-1", kind: "ORDER_CONFIRMED", title: "Your order is confirmed", body: "Order 123 is now in production.", data: { url: "/account/orders/123" }, read: false }]} />);
    assert.match(html, /Notifications/); assert.match(html, />1</); assert.match(html, /Your order is confirmed/); assert.match(html, /account\/orders\/123/); assert.doesNotMatch(html, /token=/); assert.doesNotMatch(html, /artwork/);
  });
});
