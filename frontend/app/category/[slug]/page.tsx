import type { Metadata } from "next";
import { notFound } from "next/navigation";
import Link from "next/link";
import { CatalogListing } from "@/components/catalog-listing";
import { getCategory, getProducts } from "@/lib/api";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const category = await getCategory(slug);
  return category ? { title: category.name, description: category.description || `Shop ${category.name} at Printezy.shop.` } : {};
}

export default async function CategoryPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const category = await getCategory(slug);
  if (!category) notFound();
  const products = await getProducts(`page_size=24&category=${encodeURIComponent(slug)}`);

  return <main className="wrap section category-page"><nav className="crumb" aria-label="Breadcrumb"><Link href="/">Home</Link> / <Link href="/shop">All products</Link> / {category.name}</nav><div className="section-heading"><div><span className="kicker">Shop by category</span><h1>{category.name}</h1><p>{category.description || `Explore customisable ${category.name.toLowerCase()} from approved sellers.`}</p></div></div><CatalogListing products={products} initialCategory={slug}/></main>;
}
