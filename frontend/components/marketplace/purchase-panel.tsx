"use client";

import Link from "next/link";
import { useState } from "react";
import type { Product, ProductEngagement } from "@/lib/types";
import { cartRequest } from "@/lib/cart-api";
import { directCartPayload } from "@/lib/direct-purchase";

export function PurchasePanel({ product, engagement }: { product: Product; engagement?: ProductEngagement }) {
  const [variantId, setVariantId] = useState(product.variants?.find(variant => variant.active)?.id ?? "");
  const [quantity, setQuantity] = useState(product.minimum_quantity ?? 1);
  const [busy, setBusy] = useState(false);
  const [added, setAdded] = useState(false);
  const [error, setError] = useState("");
  const customizeHref = `/products/${product.slug}/customize${variantId ? `?variant=${encodeURIComponent(variantId)}` : ""}`;
  const firstTier = product.price_tiers.find(tier => tier.min_quantity > 1);
  async function addDirect(checkout: boolean) {
    setError(""); setAdded(false);
    try {
      const payload = directCartPayload(product, variantId, quantity);
      setBusy(true);
      await cartRequest("/cart/items", { method: "POST", body: JSON.stringify(payload) });
      window.dispatchEvent(new Event("printeze-cart-updated"));
      if (checkout) window.location.assign("/checkout"); else setAdded(true);
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }
  return <aside className="purchase-panel" aria-label="Purchase options">
    <span className="kicker">{product.category_name}</span><h1>{product.name}</h1>
    {!product.is_demo && <div className="detail-review-summary">{engagement?.review_count ? <><span aria-label={`${engagement.average_rating} out of 5 stars`}>★ {engagement.average_rating?.toFixed(1)}</span> · {engagement.review_count} verified {engagement.review_count === 1 ? "review" : "reviews"}</> : <span>No verified reviews yet</span>}</div>}
    <p>{product.short_description || product.description}</p>
    {product.is_demo ? <div className="demo-preview-notice" role="status"><strong>Demo preview</strong><p>This is an example product, not an available listing. Pricing, customization and checkout are disabled until a genuine product is published.</p><Link className="btn btn-secondary" href="/catalogue">Browse the catalogue</Link></div> : <>
    {product.seller ? <Link className="seller-summary" href={`/stores/${product.seller.id}`}><small>Made and fulfilled by</small><strong>{product.seller.shop_name}</strong><span>{product.seller.city}, {product.seller.state}</span></Link> : null}
    <div className="detail-price"><small>Starting at</small> ₹{Number(product.starting_price).toLocaleString("en-IN")}</div>
    {product.variants?.some(variant => variant.active) ? <label>Choose colour / size<select className="field" value={variantId} onChange={event => setVariantId(event.target.value)}>{product.variants.filter(variant => variant.active).map(variant => <option key={variant.id} value={variant.id}>{[variant.colour, variant.size, variant.material].filter(Boolean).join(" / ")}</option>)}</select></label> : null}
    <label>Quantity<input className="field direct-quantity" type="number" inputMode="numeric" min={product.minimum_quantity ?? 1} max={product.track_inventory ? product.variants?.find(variant => variant.id === variantId)?.stock_quantity : undefined} value={quantity} onChange={event => setQuantity(Number(event.target.value))}/></label>
    <label>Delivery PIN code<input className="field" inputMode="numeric" pattern="[0-9]{6}" aria-describedby="delivery-pin-help" placeholder="Enter 6-digit PIN" maxLength={6}/></label>
    <small id="delivery-pin-help">Used to estimate availability and delivery timing.</small>
    <div className="mobile-purchase-actions direct-purchase-actions"><button className="btn btn-primary add-btn" type="button" disabled={busy} onClick={()=>void addDirect(true)}>Buy Now</button><button className="btn btn-secondary add-btn" type="button" disabled={busy} onClick={()=>void addDirect(false)}>Add to Cart</button><Link className="btn btn-secondary add-btn" href={customizeHref}>Customise this product</Link>{product.bulk_available ? <Link className="btn btn-secondary add-btn" href={`/quotes/new?product=${product.slug}`}>Request bulk quote{firstTier ? ` · ${firstTier.min_quantity}+` : ""}</Link> : null}</div>
    {added && <p role="status">Added to cart without customization. <Link href="/cart">View cart</Link></p>}{error && <p className="form-error" role="alert">{error}</p>}
    <div className="mobile-action-order">Secure artwork · Seller-reviewed production · Order tracking</div>
    </>}
  </aside>;
}
