import { HomePage } from "@/components/home-page";
import { getBulkSolutions, getCategories, getCollections, getProducts } from "@/lib/api";
import type { Metadata } from "next";

export const metadata: Metadata = { alternates: { canonical: "/" } };

export const dynamic = "force-dynamic";

export default async function Page() {
  const [products, categories, collections, solutions] = await Promise.all([getProducts(), getCategories(), getCollections(), getBulkSolutions()]);
  return <HomePage products={products} categories={categories} collections={collections} solutions={solutions}/>;
}
