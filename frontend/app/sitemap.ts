import type { MetadataRoute } from "next";
import { getProductPage } from "@/lib/api";
export const dynamic = "force-dynamic";
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const base = process.env.NEXT_PUBLIC_SITE_URL ?? "https://printezy.shop";
  const products = [];
  for (let page = 1; ; page += 1) {
    const result = await getProductPage(`page_size=100&page=${page}`);
    products.push(...result.items);
    if (!result.items.length || page * 100 >= result.total) break;
  }
  const routes = ["", "/catalogue", "/shop", "/help", "/personalised-gifts", "/personalised-mugs", "/custom-t-shirts", "/custom-caps", "/id-card-printing", "/magazine-printing", "/pamphlet-printing", "/bulk", "/bulk/schools-colleges", "/bulk/corporate", "/bulk/events"];
  return [...routes.map(route=>({url:`${base}${route}`,lastModified:new Date()})), ...products.filter(product=>!product.is_demo).map(product=>({url:`${base}/products/${product.slug}`,lastModified:new Date()}))];
}
