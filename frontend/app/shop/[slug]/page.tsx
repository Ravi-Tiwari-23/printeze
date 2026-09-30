import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getProducts, getProduct } from "@/lib/api";
import { ProductCustomizer } from "@/components/product-customizer";
import Link from "next/link";
import { ProductCard } from "@/components/product-card";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }): Promise<Metadata> {
  const { slug } = await params;
  const product = await getProduct(slug);
  return product ? { title: product.name, description: product.description, alternates: { canonical: `/shop/${slug}` }, openGraph: { title: product.name, description: product.description, type: "website", images: product.media[0] ? [product.media[0].url] : [] } } : {};
}

export default async function ProductPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const products = await getProducts();
  const product = await getProduct(slug);
  if (!product) notFound();
  const jsonLd = { "@context": "https://schema.org", "@type": "Product", name: product.name, description: product.description, offers: { "@type": "Offer", priceCurrency: "INR", price: product.starting_price } };
  const related = products.filter(item => item.slug !== product.slug && (item.category_name === product.category_name || item.tags.some(tag => product.tags.includes(tag)))).slice(0,4);
  return <main className="detail"><div className="wrap"><div className="crumb"><Link href="/">Home</Link> / <Link href="/shop">Shop</Link> / {product.name}</div><script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g,"\\u003c") }}/><ProductCustomizer product={product}/><section className="product-information"><h2>Made for your idea</h2><p>{product.description}</p>{Object.entries(product.specifications??{}).map(([key,value])=><details key={key}><summary>{key}</summary><p>{value}</p></details>)}<details><summary>Print information & artwork</summary><p>Upload your original PNG or JPG. Keep important content inside the marked print area. Our team can help prepare a print-ready design.</p></details><details><summary>Delivery & production</summary><p>Production and delivery timing are confirmed for your order. Design requests require proof approval before printing.</p></details><details><summary>Customisation FAQ</summary><p>You can add text, photos, logos or artwork according to the options shown above. Share your idea if you need design help.</p></details></section>{related.length > 0 && <section className="related-section"><div className="section-heading"><div><span className="kicker">You may also like</span><h2>More ways to make it yours.</h2></div></div><div className="product-grid four-up">{related.map(item=><ProductCard product={item} key={item.id}/>)}</div></section>}</div></main>;
}
