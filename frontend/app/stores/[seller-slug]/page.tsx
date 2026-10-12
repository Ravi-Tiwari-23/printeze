import { notFound } from "next/navigation";
import { ProductCard } from "@/components/product-card";
import type { Product } from "@/lib/types";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export default async function SellerStorefrontPage({ params }: { params: Promise<{ "seller-slug": string }> }) {
  const { "seller-slug": reference } = await params;
  const response = await fetch(`${apiUrl}/stores/${encodeURIComponent(reference)}`, { cache: "no-store" });
  if (response.status === 404) notFound();
  if (!response.ok) throw new Error("Seller storefront is temporarily unavailable.");
  const data: { seller: { shop_name: string; description: string; city: string; state: string }; products: Product[]; total: number } = await response.json();
  return <main><section className="storefront-hero"><div className="wrap"><span className="kicker">Printezy.shop seller</span><h1>{data.seller.shop_name}</h1><p>{data.seller.description}</p><small>{data.seller.city}, {data.seller.state} · {data.total} published products</small></div></section><section className="wrap section"><h2>Products from {data.seller.shop_name}</h2>{data.products.length ? <div className="product-grid four-up">{data.products.map(product => <ProductCard key={product.id} product={product} />)}</div> : <div className="empty-state">This seller has no published products right now.</div>}</section></main>;
}
