"use client";

import { ProductImage } from "@/components/product-image";
import { Expand } from "lucide-react";
import { useState } from "react";
import type { Product } from "@/lib/types";

export function ProductGallery({ product }: { product: Product }) {
  const images = product.mockups?.length ? product.mockups.map(item => ({ url: item.image_url, role: item.view, colour: item.colour, alt: product.media.find(media => media.url === item.image_url)?.alt ?? `${product.name} ${item.view}`, crop: product.media.find(media => media.url === item.image_url)?.crop })) : product.media.map(item => ({ url: item.url, role: item.role, colour: "", alt: item.alt || `${product.name} ${item.role}`, crop: item.crop }));
  const [selected, setSelected] = useState(0);
  const [zoomed, setZoomed] = useState(false);
  const image = images[selected];
  return <section className="premium-gallery marketplace-gallery" aria-label="Product gallery"><div className={`premium-gallery-main ${zoomed ? "zoomed" : ""}`}><ProductImage src={image?.url} alt={image?.alt ?? `${product.name} image unavailable`} crop={image?.crop} priority sizes="(max-width:800px) 100vw, 55vw"/><button className="premium-gallery-zoom" type="button" onClick={() => setZoomed(value => !value)} aria-label="Zoom product image" aria-pressed={zoomed}><Expand size={19}/></button></div><div className="premium-gallery-thumbs" aria-label="Product views">{images.map((item, index) => <button type="button" aria-label={`View ${item.alt}`} aria-pressed={selected === index} onClick={() => {setSelected(index);setZoomed(false);}} key={`${item.role}-${item.colour}-${index}`}><span className="premium-gallery-thumb-image"><ProductImage src={item.url} alt="" crop={item.crop} sizes="88px"/></span><small>{item.role}{item.colour ? ` · ${item.colour}` : ""}</small></button>)}</div></section>;
}
