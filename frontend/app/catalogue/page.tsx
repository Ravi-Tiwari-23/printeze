import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, BookOpen, BriefcaseBusiness, Coffee, Gift, GraduationCap, Palette, Shirt, Tickets } from "lucide-react";
import { getCatalogueOverview } from "@/lib/api";
import { ProductCard } from "@/components/product-card";
import { BreadcrumbJsonLd } from "@/components/breadcrumb-json-ld";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Custom printing catalogue", description: "Explore custom apparel, gifts, institutional print and business printing at Printezy.shop.", alternates: { canonical: "/catalogue" } };

const collections = [
  { label: "Apparel", description: "Custom T-shirts and wearable ideas", href: "/custom-t-shirts", icon: Shirt },
  { label: "Mugs", description: "Personalised drinkware", href: "/personalised-mugs", icon: Coffee },
  { label: "Caps", description: "Custom headwear", href: "/custom-caps", icon: Palette },
  { label: "Personalised gifts", description: "Thoughtful gifts made yours", href: "/personalised-gifts", icon: Gift },
  { label: "Business printing", description: "Print for teams and brands", href: "/bulk/corporate", icon: BriefcaseBusiness },
  { label: "Schools & institutions", description: "Identity and campus printing", href: "/bulk/schools-colleges", icon: GraduationCap },
  { label: "Event merchandise", description: "Coordinated print for events", href: "/bulk/events", icon: Tickets },
  { label: "Printed publications", description: "Magazines and printed materials", href: "/magazine-printing", icon: BookOpen },
] as const;

export default async function CataloguePage() {
  const { status, categories, products } = await getCatalogueOverview();
  return <main className="wrap section catalogue-page">
    <BreadcrumbJsonLd items={[{ name: "Home", path: "/" }, { name: "Catalogue", path: "/catalogue" }]}/>
    <nav className="breadcrumbs" aria-label="Breadcrumb"><Link href="/">Home</Link><span aria-hidden="true">/</span><span aria-current="page">Catalogue</span></nav>
    <header className="catalogue-intro"><span className="kicker">Find your next project</span><h1>Explore the Printezy catalogue</h1><p>Start with a collection, then explore published products and clearly marked previews. Only genuine available products show current pricing and purchase options.</p></header>
    <section aria-labelledby="collections-title"><div className="section-heading"><h2 id="collections-title">Shop by collection</h2></div><div className="catalogue-collection-grid">{collections.map(({ label, description, href, icon: Icon }) => <Link className="catalogue-collection-card" href={href} key={href}><span className="catalogue-collection-icon"><Icon aria-hidden="true"/></span><span><strong>{label}</strong><small>{description}</small></span><ArrowRight aria-hidden="true" size={17}/></Link>)}</div></section>
    {categories.length > 0 && <section className="catalogue-real-categories" aria-labelledby="live-categories-title"><div className="section-heading"><h2 id="live-categories-title">Live categories</h2></div><div className="catalogue-category-links">{categories.filter(category => category.active !== false).map(category => <Link key={category.id} href={`/category/${category.slug}`}>{category.name}<ArrowRight size={14} aria-hidden="true"/></Link>)}</div></section>}
    <section className="catalogue-live-products" aria-labelledby="live-products-title"><div className="section-heading"><div><h2 id="live-products-title">Products and previews</h2><p>Cards come from the catalogue API; demo records are clearly labeled and cannot be purchased.</p></div><Link className="text-link" href="/shop">Browse all <ArrowRight size={16}/></Link></div>{status === "unavailable" ? <div className="empty-state" role="alert">Catalogue temporarily unavailable. Please try again later or explore the collections above.</div> : products.length ? <div className="product-grid reference-products">{products.map(product => <ProductCard key={product.id} product={product}/>)}</div> : <div className="empty-state">No live products are available right now. Explore collections or check back later.</div>}</section>
  </main>;
}
