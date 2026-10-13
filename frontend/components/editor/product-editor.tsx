"use client";

import { useEffect, useMemo, useReducer, useState } from "react";
import type { Product } from "@/lib/types";
import { cartRequest } from "@/lib/cart-api";
import { fromDesignDocument, loadDesign, saveDesign, uploadArtwork } from "@/lib/design-api";
import { DesignCanvas } from "./design-canvas";
import { createDesignState, designReducer, serializeDesign } from "./design-state";
import { EditorToolbar } from "./editor-toolbar";

export function ProductEditor({ product, initialDesignId, initialVariantId }: { product: Product; initialDesignId?: string; initialVariantId?: string }) {
  const views = useMemo(() => [...new Set([...(product.print_areas?.map(area => area.view ?? area.name) ?? []), ...(product.mockups?.map(mockup => mockup.view) ?? []), "Front"])], [product]);
  const [state, dispatch] = useReducer(designReducer, undefined, () => {
    const initial = createDesignState(product.id, views);
    const variant = product.variants?.find(item => item.active && item.id === initialVariantId);
    return variant ? { ...initial, variantId: variant.id ?? null, colour: variant.colour } : initial;
  });
  const [name, setName] = useState(`${product.name} design`);
  const [savedId, setSavedId] = useState<string | undefined>(initialDesignId);
  const [savedVersion, setSavedVersion] = useState<number>();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const modes = product.customization_config.modes ?? [];
  const allowText = modes.includes("TEXT");
  const allowImage = modes.some(mode => ["PHOTO", "LOGO", "ARTWORK_UPLOAD"].includes(mode));
  const selected = state.views[state.activeView]?.layers.find(layer => layer.id === state.selectedLayerId);
  // Legacy catalogue preview zones use percentages; saved-design bounds use
  // normalized units. Retain whole-canvas mode for those legacy preview zones.
  const printArea = product.print_areas?.find(area => area.active && (area.view ?? area.name) === state.activeView && Object.values(area.position).every(value => value >= 0 && value <= 1) && area.position.left + area.position.width <= 1 && area.position.top + area.position.height <= 1);
  const printAreaId = printArea?.id;

  useEffect(() => {
    if (!initialDesignId) return;
    loadDesign(initialDesignId).then(saved => {
      if (saved.product_id !== product.id) throw new Error("This design belongs to another product.");
      setName(saved.name);
      setSavedId(saved.id);
      setSavedVersion(saved.version);
      dispatch({ type: "hydrate", design: fromDesignDocument(saved.document) });
    }).catch(error => setMessage((error as Error).message));
  }, [initialDesignId, product.id]);

  async function upload(file: File) {
    setBusy(true); setMessage("");
    try {
      const asset = await uploadArtwork(file);
      dispatch({ type: "add", layer: { id: crypto.randomUUID(), kind: "image", printAreaId, assetId: asset.id, assetUrl: URL.createObjectURL(file), x: .3, y: .25, width: .4, height: .4, rotation: 0 } });
    } catch (error) { setMessage((error as Error).message); }
    finally { setBusy(false); }
  }

  async function persist() {
    setBusy(true); setMessage("");
    try {
      const saved = await saveDesign(name, serializeDesign(state), savedId, savedVersion);
      setSavedId(saved.id); setSavedVersion(saved.version); setMessage("Design saved to your account.");
      return saved.id;
    } catch (error) { setMessage((error as Error).message); return undefined; }
    finally { setBusy(false); }
  }

  async function addToCart() {
    const designId = await persist();
    if (!designId) return;
    setBusy(true);
    try {
      await cartRequest("/cart/items", { method: "POST", body: JSON.stringify({ product_id: product.id, variant_id: state.variantId, quantity: 1, customization: { colour: state.colour }, saved_design_id: designId }) });
      window.dispatchEvent(new Event("printeze-cart-updated"));
      setMessage("Saved design added to your cart.");
    } catch (error) { setMessage((error as Error).message); }
    finally { setBusy(false); }
  }

  return <section className="live-editor"><header><div><span className="kicker">Live customisation studio</span><h1>{product.name}</h1></div><div className="editor-save"><label>Design name<input value={name} maxLength={180} onChange={event => setName(event.target.value)}/></label><button className="btn btn-outline" disabled={busy || !name.trim()} type="button" onClick={persist}>Save design</button><button className="btn btn-primary" disabled={busy || !name.trim()} type="button" onClick={addToCart}>Add design to cart</button></div></header><div className="editor-variant-row"><label>Variant<select aria-label="Variant" value={state.variantId ?? ""} onChange={event => { const variant = product.variants?.find(item => item.id === event.target.value); dispatch({ type: "variant", variantId: event.target.value || null, colour: variant?.colour }); }}><option value="">Base product</option>{product.variants?.filter(item => item.active).map(item => <option value={item.id} key={item.id}>{[item.colour, item.size, item.material].filter(Boolean).join(" / ") || item.sku}</option>)}</select></label><nav aria-label="Printable views">{views.map(view => <button type="button" aria-pressed={state.activeView === view} key={view} onClick={() => dispatch({ type: "view", view })}>{view}</button>)}</nav></div><details className="mobile-editor-tools" open><summary>Design tools</summary><EditorToolbar state={state} dispatch={dispatch} allowText={allowText} allowImage={allowImage} onUpload={upload} printAreaId={printAreaId} printAreaBounds={printArea?.position}/></details><section className="editor-workspace"><DesignCanvas state={state} onSelect={id => dispatch({ type: "select", id })} onMove={(id, x, y) => dispatch({ type: "move", id, x, y })}/><aside aria-label="Selected layer properties"><h2>Layer properties</h2>{selected ? <>{selected.kind === "text" ? <><label>Text<input value={selected.text ?? ""} onChange={event => dispatch({ type: "update", id: selected.id, values: { text: event.target.value } })}/></label><label>Text colour<input type="color" value={selected.fill ?? "#173f35"} onChange={event => dispatch({ type: "update", id: selected.id, values: { fill: event.target.value } })}/></label><label>Font<select value={selected.fontFamily ?? "Manrope"} onChange={event => dispatch({ type: "update", id: selected.id, values: { fontFamily: event.target.value } })}><option>Manrope</option><option>Arial</option><option>Georgia</option></select></label></> : null}<label>X position<input type="number" step="0.01" value={selected.x} onChange={event => dispatch({ type: "move", id: selected.id, x: Number(event.target.value), y: selected.y })}/></label><label>Y position<input type="number" step="0.01" value={selected.y} onChange={event => dispatch({ type: "move", id: selected.id, x: selected.x, y: Number(event.target.value) })}/></label><label>Width<input type="number" min="0.01" max="1" step="0.01" value={selected.width} onChange={event => dispatch({ type: "resize", id: selected.id, width: Number(event.target.value), height: selected.height })}/></label><label>Height<input type="number" min="0.01" max="1" step="0.01" value={selected.height} onChange={event => dispatch({ type: "resize", id: selected.id, width: selected.width, height: Number(event.target.value) })}/></label><label>Rotation<input type="range" min="-180" max="180" value={selected.rotation} onChange={event => dispatch({ type: "rotate", id: selected.id, rotation: Number(event.target.value) })}/></label></> : <p>Select a layer to move, resize or rotate it.</p>}<small aria-live="polite">{message || `${state.views[state.activeView]?.layers.length ?? 0} layers on ${state.activeView}`}</small></aside></section></section>;
}
