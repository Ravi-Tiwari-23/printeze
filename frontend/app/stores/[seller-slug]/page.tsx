import Link from "next/link";

export default async function SellerStorefrontPage({ params }: { params: Promise<{ "seller-slug": string }> }) {
  const { "seller-slug": sellerSlug } = await params;
  const name = sellerSlug.split("-").filter(Boolean).map(part => `${part[0]?.toUpperCase() ?? ""}${part.slice(1)}`).join(" ");
  return <main className="account-route section"><div className="wrap account-route-card"><span className="kicker">Printeze seller</span><h1>{name || "Seller storefront"}</h1><p>Approved products from this seller appear here and remain available throughout the shared Printeze catalogue.</p><Link className="btn btn-primary" href={`/shop?seller=${encodeURIComponent(sellerSlug)}`}>Browse seller products</Link></div></main>;
}
