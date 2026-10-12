import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { createDesignState, designReducer, serializeDesign, type DesignLayer } from "../components/editor/design-state";

const text = (id: string): DesignLayer => ({ id, kind: "text", x: .2, y: .2, width: .3, height: .1, rotation: 0, text: id });

describe("design reducer", () => {
  it("adds, transforms, duplicates, orders, deletes and restores layers", () => {
    let state = createDesignState("p1", ["Front", "Back"]);
    state = designReducer(state, { type: "add", layer: text("a") });
    state = designReducer(state, { type: "add", layer: { ...text("b"), kind: "image" } });
    state = designReducer(state, { type: "move", id: "a", x: .95, y: -.2 });
    assert.equal(state.views.Front.layers[0].x, .7);
    assert.equal(state.views.Front.layers[0].y, 0);
    state = designReducer(state, { type: "resize", id: "a", width: .4, height: .2 });
    state = designReducer(state, { type: "rotate", id: "a", rotation: 45 });
    state = designReducer(state, { type: "duplicate", id: "a", newId: "c" });
    state = designReducer(state, { type: "reorder", id: "a", direction: "front" });
    assert.equal(state.views.Front.layers.at(-1)?.id, "a");
    state = designReducer(state, { type: "delete", id: "b" });
    state = designReducer(state, { type: "undo" });
    assert.equal(state.views.Front.layers.length, 3);
    state = designReducer(state, { type: "redo" });
    assert.equal(state.views.Front.layers.length, 2);
  });

  it("preserves independent views and layers across variant switches", () => {
    let state = designReducer(createDesignState("p1", ["Front", "Back"]), { type: "add", layer: text("front") });
    state = designReducer(state, { type: "view", view: "Back" });
    state = designReducer(state, { type: "add", layer: text("back") });
    state = designReducer(state, { type: "variant", variantId: "red-large", colour: "Red" });
    assert.equal(state.views.Front.layers[0].id, "front");
    assert.equal(state.views.Back.layers[0].id, "back");
    assert.equal(serializeDesign(state).variantId, "red-large");
  });
});
