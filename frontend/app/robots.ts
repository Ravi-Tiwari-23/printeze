import type { MetadataRoute } from "next";
export default function robots(): MetadataRoute.Robots {
  return { rules: [{ userAgent: "*", allow: "/", disallow: ["/admin/", "/shop-admin/", "/seller/", "/support/", "/account/", "/cart/", "/checkout/", "/quotes/"] }], sitemap: `${process.env.NEXT_PUBLIC_SITE_URL ?? "https://printezy.shop"}/sitemap.xml` };
}
