import type { MetadataRoute } from "next";
import { getProducts } from "@/lib/api";
export const dynamic = "force-dynamic";
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const base = process.env.NEXT_PUBLIC_SITE_URL ?? "https://shop.printeze.in";
  const products = await getProducts();
  const routes = ["", "/shop", "/personalised-gifts", "/personalised-mugs", "/custom-t-shirts", "/custom-caps", "/id-card-printing", "/magazine-printing", "/pamphlet-printing", "/bulk", "/bulk/schools-colleges", "/bulk/corporate", "/bulk/events"];
  return [...routes.map(route=>({url:`${base}${route}`,lastModified:new Date()})), ...products.map(product=>({url:`${base}/shop/${product.slug}`,lastModified:new Date()}))];
}
