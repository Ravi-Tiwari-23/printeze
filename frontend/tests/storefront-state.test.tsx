import assert from "node:assert/strict";
import { describe, it } from "node:test";

describe("storefront state", () => {
  it("recovers malformed wishlist storage and removes duplicate product ids", async () => {
    const state = await import("../lib/storefront-state").catch(() => null);
    assert.ok(state, "storefront state module should exist");

    assert.deepEqual(state.readAnonymousWishlist({ getItem: () => "not-json" }), []);
    assert.deepEqual(state.readAnonymousWishlist({ getItem: () => JSON.stringify(["p1", "p1", "", 7, "p2"]) }), ["p1", "p2"]);
  });

  it("counts only positive cart quantities", async () => {
    const state = await import("../lib/storefront-state").catch(() => null);
    assert.ok(state, "storefront state module should exist");

    assert.equal(state.cartItemCount({ items: [{ quantity: 2 }, { quantity: 3 }, { quantity: 0 }, { quantity: -4 }] }), 5);
    assert.equal(state.cartItemCount({}), 0);
  });

  it("selects wishlist products in saved order", async () => {
    const state = await import("../lib/storefront-state").catch(() => null);
    assert.ok(state, "storefront state module should exist");
    const products = [{ id: "p1" }, { id: "p2" }, { id: "p3" }];

    assert.deepEqual(state.filterWishlistProducts(products, ["p3", "missing", "p1"]), [products[2], products[0]]);
  });

  it("keeps saved design and customization data in quantity updates", async () => {
    const cart = await import("../lib/cart-state").catch(() => null);
    assert.ok(cart, "cart state module should exist");
    assert.deepEqual(cart.cartUpdatePayload({ product_id: "p1", variant_id: "v1", saved_design_id: "d1", customization: { text: "Hi" } }, 3), {
      product_id: "p1", variant_id: "v1", saved_design_id: "d1", customization: { text: "Hi" }, quantity: 3,
    });
  });
});
