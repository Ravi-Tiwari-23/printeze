"use client";

import Link from "next/link";
import { Gift, Minus, Palette, Plus, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { cartRequest } from "@/lib/cart-api";
import { cartUpdatePayload } from "@/lib/cart-state";
import { CART_UPDATED_EVENT } from "@/lib/storefront-state";
import { ProductImage } from "@/components/product-image";
import type { ImageCrop } from "@/lib/types";

type ServerCartItem = {
  id: string; product_id: string; variant_id: string | null; saved_design_id?: string | null; slug: string; name: string;
  is_demo?: boolean;
  quantity: number; unit_price: number; tier_label: string; media: { url: string; alt: string; crop?: ImageCrop }[];
  customization: Record<string, unknown> & { customization_mode?: string; text?: string; font?: string;
    placement?: string; options?: Record<string, string>; artwork_file_key?: string;
    design_request_reference?: string; gift?: { enabled?: boolean; packaging?: string; message?: string } };
};
type ServerCart = { items: ServerCartItem[]; total: number };

export function CartView() {
  const [cart, setCart] = useState<ServerCart | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    setBusy(true); setError("");
    try { setCart(await cartRequest("/cart")); }
    catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }, []);
  useEffect(() => { void load(); }, [load]);
  async function update(item: ServerCartItem, quantity: number) {
    setBusy(true);
    try {
      await cartRequest(`/cart/items/${item.id}`, { method: "PATCH", body: JSON.stringify(cartUpdatePayload(item, quantity)) });
      await load();
      window.dispatchEvent(new Event(CART_UPDATED_EVENT));
    } catch (reason) { setError((reason as Error).message); setBusy(false); }
  }
  async function remove(id: string) {
    setBusy(true);
    try { await cartRequest(`/cart/items/${id}`, { method: "DELETE" }); await load(); window.dispatchEvent(new Event(CART_UPDATED_EVENT)); }
    catch (reason) { setError((reason as Error).message); setBusy(false); }
  }
  const items = cart?.items ?? [];
  const containsDemo = items.some(item => item.is_demo);
  return <main className="wrap section cart-page">
    <div className="section-heading"><div><span className="kicker">Your cart</span><h2>Everything, exactly as you set it.</h2><p>Prices are rechecked by Printezy.shop whenever your cart changes.</p></div></div>
    {error && <p className="form-error" role="alert">{error}</p>}
    {busy && !cart && <div className="empty-state" role="status">Loading your cart…</div>}
    {items.length ? <div className="cart-layout"><div className="cart-items">{items.map(item => {
      const custom = item.customization; const gift = custom.gift;
      return <article className="cart-item" key={item.id}>
        <div className="cart-preview">{item.media[0] ? <ProductImage src={item.media[0].url} alt={item.media[0].alt || item.name} crop={item.media[0].crop} sizes="100px"/> : <span>Photo coming soon</span>}</div>
        <div className="cart-item-copy"><span className="cart-mode"><Palette size={13}/>{String(custom.customization_mode ?? "Product").replaceAll("_", " ")}</span><h3>{item.name}</h3>
          {custom.text && <p>Text: “{custom.text}” · {custom.font} · {custom.placement}</p>}
          {custom.artwork_file_key && <p>Original artwork uploaded securely</p>}
          {custom.design_request_reference && <p>Design request: <strong>{custom.design_request_reference}</strong></p>}
          <div className="cart-options">{Object.entries(custom.options ?? {}).map(([key, value]) => <span key={key}>{key}: {value}</span>)}</div>
          {gift?.enabled && <div className="cart-gift"><Gift size={15}/><span><strong>Gift order · {gift.packaging}</strong>{gift.message && <small>“{gift.message}”</small>}</span></div>}
          <div className="cart-actions">{item.is_demo ? <span>Demo preview · Not available to purchase</span> : <Link href={`/products/${item.slug}/customize`}>Edit customisation</Link>}</div>
        </div>
        <div className="cart-item-end">{!item.is_demo&&<><strong>₹{(Number(item.unit_price) * item.quantity).toLocaleString("en-IN")}</strong><small>{item.tier_label}</small><div className="quantity-row"><button disabled={busy || item.quantity <= 1} aria-label="Decrease quantity" onClick={() => void update(item, item.quantity - 1)}><Minus size={12}/></button>{item.quantity}<button disabled={busy} aria-label="Increase quantity" onClick={() => void update(item, item.quantity + 1)}><Plus size={12}/></button></div></>}<button disabled={busy} className="remove-button" onClick={() => void remove(item.id)} aria-label={`Remove ${item.name}`}><Trash2 size={16}/></button></div>
      </article>;
    })}</div><aside className="cart-summary"><h3>Order summary</h3><div><span>Subtotal</span><strong>₹{Number(cart?.total ?? 0).toLocaleString("en-IN")}</strong></div><div><span>Delivery</span><small>Calculated after address</small></div>{containsDemo ? <p role="alert">Remove demo previews from your cart before checkout.</p> : <><p>The backend has verified every product, quantity, variant, print area and unit price.</p><Link className="btn btn-primary add-btn" href="/checkout">Continue to checkout</Link></>}<Link className="text-link center" href="/shop">Continue shopping</Link></aside></div> : cart && !busy ? <div className="empty-state">Your cart is waiting for something personal.<div><Link className="btn btn-primary" href="/shop">Explore the shop</Link></div></div> : null}
  </main>;
}
