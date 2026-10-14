import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getProducts, getProduct, getProductEngagement } from "@/lib/api";
import { MarketplaceProductDetail } from "@/components/marketplace/product-detail";
import Link from "next/link";
import { BreadcrumbJsonLd } from "@/components/breadcrumb-json-ld";
import "@/app/product-detail-reference.css";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const product = await getProduct(slug);
  return product ? { title: product.name, description: product.description, alternates: { canonical: `/products/${slug}` }, robots: product.is_demo ? { index: false, follow: false } : undefined, openGraph: { title: product.name, description: product.description, type: "website", images: product.media[0] ? [product.media[0].url] : [] } } : {};
}

export default async function ProductPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const products = await getProducts();
  const [product, engagement] = await Promise.all([getProduct(slug), getProductEngagement(slug)]);
  if (!product) notFound();
  const jsonLd = !product.is_demo ? { "@context": "https://schema.org", "@type": "Product", name: product.name, description: product.description, offers: { "@type": "Offer", priceCurrency: "INR", price: product.starting_price } } : null;
  const related = products.filter(item => item.slug !== product.slug && (item.category_name === product.category_name || item.tags.some(tag => product.tags.includes(tag)))).slice(0,4);
  return <main className="detail"><div className="wrap"><BreadcrumbJsonLd items={[{name:"Home",path:"/"},{name:"Shop",path:"/shop"},{name:product.name,path:`/products/${slug}`}]}/><nav className="crumb" aria-label="Breadcrumb"><Link href="/">Home</Link> / <Link href="/shop">Shop</Link> / {product.name}</nav>{jsonLd&&<script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g,"\\u003c") }}/>}<MarketplaceProductDetail product={product} related={related} engagement={engagement}/></div></main>;
}
