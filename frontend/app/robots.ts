import type { MetadataRoute } from "next";
export default function robots(): MetadataRoute.Robots {
  return { rules: [{ userAgent: "*", allow: "/", disallow: ["/admin/", "/account/", "/cart/", "/checkout/"] }], sitemap: `${process.env.NEXT_PUBLIC_SITE_URL ?? "https://shop.printeze.in"}/sitemap.xml` };
}
