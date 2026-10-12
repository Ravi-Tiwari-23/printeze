"use client";

import { useMemo, useReducer } from "react";
import type { Product } from "@/lib/types";
import { DesignCanvas } from "./design-canvas";
import { createDesignState, designReducer, serializeDesign } from "./design-state";
import { EditorToolbar } from "./editor-toolbar";

export function ProductEditor({ product }: { product: Product }) {
  const views = useMemo(() => [...new Set([...(product.print_areas?.map(area => area.view ?? area.name) ?? []), ...(product.mockups?.map(mockup => mockup.view) ?? []), "Front"])], [product]);
  const [state, dispatch] = useReducer(designReducer, createDesignState(product.id, views));
  const modes = product.customization_config.modes ?? [];
  const allowText = modes.includes("TEXT");
  const allowImage = modes.some(mode => ["PHOTO", "LOGO", "ARTWORK_UPLOAD"].includes(mode));
  const selected = state.views[state.activeView]?.layers.find(layer => layer.id === state.selectedLayerId);

  return <main className="live-editor"><header><div><span className="kicker">Live customisation studio</span><h1>{product.name}</h1></div><button className="btn btn-primary" type="button" onClick={() => navigator.clipboard?.writeText(JSON.stringify(serializeDesign(state)))}>Copy design JSON</button></header><div className="editor-variant-row"><label>Variant<select value={state.variantId ?? ""} onChange={event => { const variant = product.variants?.find(item => item.id === event.target.value); dispatch({ type: "variant", variantId: event.target.value || null, colour: variant?.colour }); }}><option value="">Base product</option>{product.variants?.filter(item => item.active).map(item => <option value={item.id} key={item.id}>{[item.colour, item.size, item.material].filter(Boolean).join(" / ") || item.sku}</option>)}</select></label><nav aria-label="Printable views">{views.map(view => <button type="button" aria-pressed={state.activeView === view} key={view} onClick={() => dispatch({ type: "view", view })}>{view}</button>)}</nav></div><details className="mobile-editor-tools" open><summary>Design tools</summary><EditorToolbar state={state} dispatch={dispatch} allowText={allowText} allowImage={allowImage}/></details><section className="editor-workspace"><DesignCanvas state={state} onSelect={id => dispatch({ type: "select", id })}/><aside aria-label="Selected layer properties"><h2>Layer properties</h2>{selected ? <><label>X position<input type="number" step="0.01" value={selected.x} onChange={event => dispatch({ type: "move", id: selected.id, x: Number(event.target.value), y: selected.y })}/></label><label>Y position<input type="number" step="0.01" value={selected.y} onChange={event => dispatch({ type: "move", id: selected.id, x: selected.x, y: Number(event.target.value) })}/></label><label>Rotation<input type="range" min="-180" max="180" value={selected.rotation} onChange={event => dispatch({ type: "rotate", id: selected.id, rotation: Number(event.target.value) })}/></label></> : <p>Select a layer to move, resize or rotate it.</p>}<small aria-live="polite">{state.views[state.activeView]?.layers.length ?? 0} layers on {state.activeView}</small></aside></section></main>;
}
