import type { Metadata } from "next";
import { getProducts } from "@/lib/api";
import { CatalogListing } from "@/components/catalog-listing";

export const metadata: Metadata = { title: "Shop custom gifts and print", description: "Explore personalised gifts, apparel and printing from Printezy.shop." };
export const dynamic = "force-dynamic";

export default async function ShopPage({searchParams}:{searchParams:Promise<{q?:string;category?:string}>}) {
  const filters=await searchParams;
  const query = new URLSearchParams({page_size:"24", ...(filters.q ? {q:filters.q} : {}), ...(filters.category ? {category:filters.category} : {})});
  const products = await getProducts(query.toString());
  return <main className="wrap section"><div className="section-heading"><div><span className="eyebrow">The collection</span><h2 style={{marginTop:14}}>Find your next favourite.</h2><p>Custom printed, thoughtfully made, always personal.</p></div></div><CatalogListing key={`${filters.q ?? ""}:${filters.category ?? ""}`} products={products} initialSearch={filters.q??""} initialCategory={filters.category??""}/></main>;
}
