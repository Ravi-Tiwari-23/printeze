import type { Metadata } from "next";
import { getProductPage } from "@/lib/api";
import { CatalogListing } from "@/components/catalog-listing";

export const metadata: Metadata = { title: "Shop custom gifts and print", description: "Explore personalised gifts, apparel and printing from Printezy.shop.", alternates: { canonical: "/shop" } };
export const dynamic = "force-dynamic";

export default async function ShopPage({searchParams}:{searchParams:Promise<{q?:string;category?:string}>}) {
  const filters=await searchParams;
  const query = new URLSearchParams({page_size:"24", ...(filters.q ? {q:filters.q} : {}), ...(filters.category ? {category:filters.category} : {})});
  const result = await getProductPage(query.toString()).catch(() => null);
  return <main className="wrap section"><div className="section-heading"><div><span className="eyebrow">The collection</span><h1 style={{marginTop:14}}>Find your next favourite.</h1><p>Custom printed, thoughtfully made, always personal.</p></div></div><CatalogListing key={`${filters.q ?? ""}:${filters.category ?? ""}`} products={result?.items ?? []} initialTotal={result?.total ?? 0} initialError={!result} initialSearch={filters.q??""} initialCategory={filters.category??""}/></main>;
}
