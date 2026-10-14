"use client";

import { useState } from "react";
import type { Product, ProductEngagement } from "@/lib/types";

type Tab = "description" | "specifications" | "shipping" | "reviews" | "faq";
const tabs: { id: Tab; label: string }[] = [
  { id: "description", label: "Description" },
  { id: "specifications", label: "Specifications" },
  { id: "shipping", label: "Shipping & Delivery" },
  { id: "reviews", label: "Reviews" },
  { id: "faq", label: "FAQ" },
];

export function ProductInfoTabs({ product, engagement }: { product: Product; engagement: ProductEngagement }) {
  const [active, setActive] = useState<Tab>("description");
  return <section className="premium-product-information" aria-label="Product information">
    <div className="premium-product-tabs" role="tablist" aria-label="Product details">{tabs.map(tab => <button key={tab.id} id={`tab-${tab.id}`} role="tab" type="button" aria-selected={active === tab.id} aria-controls={`panel-${tab.id}`} onClick={() => setActive(tab.id)}>{tab.label}{tab.id === "reviews" && engagement.review_count ? ` (${engagement.review_count})` : ""}</button>)}</div>
    <div className="premium-product-tab-panel" role="tabpanel" id={`panel-${active}`} aria-labelledby={`tab-${active}`}>
      {active === "description" && <><h2>Product Description</h2><p>{product.description}</p>{product.print_areas?.length ? <p>Available print areas: {product.print_areas.map(area => area.name).join(", ")}.</p> : null}</>}
      {active === "specifications" && <><h2>Specifications</h2>{Object.entries(product.specifications ?? {}).length ? <dl className="premium-product-specifications">{Object.entries(product.specifications ?? {}).map(([name, value]) => <div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl> : <p>No additional specifications have been supplied for this product.</p>}</>}
      {active === "shipping" && <><h2>Shipping &amp; Delivery</h2><p>Enter a delivery PIN code above to check available delivery options. Timing and charges are confirmed during checkout.</p></>}
      {active === "reviews" && <><h2>Verified customer reviews</h2>{engagement.review_count ? engagement.reviews.map(review => <article className="premium-product-review" key={review.id}><strong>{review.title || `${review.rating} out of 5`}</strong><small>{review.rating} / 5 · Verified purchase</small><p>{review.body}</p></article>) : <p>No verified reviews yet.</p>}</>}
      {active === "faq" && <><h2>Product FAQ</h2>{engagement.questions.length ? engagement.questions.map(question => <details key={question.id}><summary>{question.question}</summary><p>{question.answer ?? "Awaiting an answer."}</p></details>) : <p>No product questions have been answered yet. <a href="/help">Contact support</a> if you need more information.</p>}</>}
    </div>
  </section>;
}
