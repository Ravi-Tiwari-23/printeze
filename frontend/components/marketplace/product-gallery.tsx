"use client";

import { ProductImage } from "@/components/product-image";
import { useState } from "react";
import type { Product } from "@/lib/types";

export function ProductGallery({ product }: { product: Product }) {
  const images = product.mockups?.length ? product.mockups.map(item => ({ url: item.image_url, role: item.view, colour: item.colour, crop: product.media.find(media => media.url === item.image_url)?.crop })) : product.media.map(item => ({ url: item.url, role: item.role, colour: "", crop: item.crop }));
  const [selected, setSelected] = useState(0);
  const [zoomed, setZoomed] = useState(false);
  const image = images[selected];
  return <section className="marketplace-gallery" aria-label="Product gallery"><button className={zoomed ? "marketplace-gallery-main zoomed" : "marketplace-gallery-main"} type="button" onClick={() => setZoomed(value => !value)} aria-label="Toggle image zoom" aria-pressed={zoomed}><ProductImage src={image?.url} alt={`${product.name} ${image?.role ?? "image unavailable"} ${image?.colour ?? ""}`.trim()} crop={image?.crop} priority sizes="(max-width:800px) 100vw, 55vw"/></button><div className="marketplace-thumbs">{images.map((item, index) => <button type="button" aria-pressed={selected === index} onClick={() => setSelected(index)} key={`${item.role}-${item.colour}-${index}`}>{item.role}<small>{item.colour}</small></button>)}</div></section>;
}
