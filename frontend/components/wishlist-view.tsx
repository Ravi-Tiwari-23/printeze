"use client";

import { useEffect, useState } from "react";
import { ProductCard } from "@/components/product-card";
import { filterWishlistProducts, WISHLIST_UPDATED_EVENT } from "@/lib/storefront-state";
import { getWishlistSnapshot } from "@/lib/wishlist-api";
import type { Product } from "@/lib/types";

export function WishlistView({ products }: { products: Product[] }) {
  const [ids, setIds] = useState<string[] | null>(null);
  const [accountProducts, setAccountProducts] = useState<Product[]>([]);
  useEffect(() => {
    const refresh = () => { void getWishlistSnapshot().then((data) => { setIds(data.ids); setAccountProducts(data.products); }); };
    refresh();
    window.addEventListener(WISHLIST_UPDATED_EVENT, refresh);
    window.addEventListener("storage", refresh);
    return () => { window.removeEventListener(WISHLIST_UPDATED_EVENT, refresh); window.removeEventListener("storage", refresh); };
  }, []);
  const items = accountProducts.length ? accountProducts : filterWishlistProducts(products, ids ?? []);
  if (ids === null) return <p role="status">Loading your wishlist…</p>;
  if (!items.length) return <div className="empty-state"><h2>Your wishlist is ready for ideas.</h2><p>Save products with the heart button and they will appear here.</p></div>;
  return <div className="product-grid four-up">{items.map((product) => <ProductCard product={product} key={product.id}/>)}</div>;
}
