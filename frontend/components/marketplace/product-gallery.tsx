"use client";

import Image from "next/image";
import { useState } from "react";
import type { Product } from "@/lib/types";

export function ProductGallery({ product }: { product: Product }) {
  const images = product.mockups?.length ? product.mockups.map(item => ({ url: item.image_url, role: item.view, colour: item.colour })) : product.media.map(item => ({ url: item.url, role: item.role, colour: "" }));
  const [selected, setSelected] = useState(0);
  const [zoomed, setZoomed] = useState(false);
  const image = images[selected] ?? { url: "/images/products/catalog-sheet-core.png", role: "Product", colour: "" };
  return <section className="marketplace-gallery" aria-label="Product gallery"><button className={zoomed ? "marketplace-gallery-main zoomed" : "marketplace-gallery-main"} type="button" onClick={() => setZoomed(value => !value)} aria-label="Toggle image zoom"><Image src={image.url} alt={`${product.name} ${image.role} ${image.colour}`} fill sizes="(max-width:800px) 100vw, 55vw" style={{ objectFit: "contain" }}/></button><div className="marketplace-thumbs">{images.map((item, index) => <button type="button" aria-pressed={selected === index} onClick={() => setSelected(index)} key={`${item.role}-${item.colour}-${index}`}>{item.role}<small>{item.colour}</small></button>)}</div></section>;
}
