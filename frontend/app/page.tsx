import { HomePage } from "@/components/home-page";
import { getBulkSolutions, getCollections, getProducts } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function Page() {
  const [products, collections, solutions] = await Promise.all([getProducts(), getCollections(), getBulkSolutions()]);
  return <HomePage products={products} collections={collections} solutions={solutions}/>;
}
