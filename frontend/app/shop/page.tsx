import type { Metadata } from "next";
import { getProducts } from "@/lib/api";
import { CatalogListing } from "@/components/catalog-listing";

export const metadata: Metadata = { title: "Shop custom gifts and print", description: "Explore personalized gifts, apparel and printing from Printeze Shop." };
export const dynamic = "force-dynamic";

export default async function ShopPage({searchParams}:{searchParams:Promise<{q?:string;category?:string}>}) {
  const filters=await searchParams;
  const products = await getProducts();
  return <main className="wrap section"><div className="section-heading"><div><span className="eyebrow">The collection</span><h2 style={{marginTop:14}}>Find your next favourite.</h2><p>Custom printed, thoughtfully made, always personal.</p></div></div>{products.length ? <CatalogListing products={products} initialSearch={filters.q??""} initialCategory={filters.category??""}/> : <div className="empty-state">The catalogue is unavailable right now. Please try again shortly.</div>}</main>;
}
