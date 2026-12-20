"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowRight, Building2, Gift, GraduationCap, Headphones, PackageCheck, Palette, Pencil, ShieldCheck, Truck } from "lucide-react";
import { CategoryShortcuts } from "@/components/home/category-shortcuts";
import { HelpFaq } from "@/components/home/help-faq";
import { HeroCarousel } from "@/components/home/hero-carousel";
import { ProductCard } from "@/components/product-card";
import { ProductImage } from "@/components/product-image";
import type { BulkSolution, Category, Collection, Product } from "@/lib/types";

export function HomePage({ products, categories, collections, solutions }: { products: Product[]; categories: Category[]; collections: Collection[]; solutions: BulkSolution[] }) {
  const featuredProducts = products.filter((product) => product.featured);
  const featured = [...new Map([...featuredProducts, ...products].map(product => [product.id, product])).values()];
  const kinds = ["shirt", "mug", "cap", "id-card", "flyer", "magazine"];
  const popular = kinds.flatMap(kind => featured.find(product => product.preview_kind === kind) ?? []).slice(0, 6);
  const displayed = [...popular, ...featured.filter(product => !popular.includes(product))].slice(0, 6);
  const promoted = featured[0] ?? products[0];
  const customisable = products.find((product) => product.customizable && !product.is_demo);
  const previewProduct = customisable ?? promoted;
  const demoOnly = displayed.length > 0 && displayed.every(product => product.is_demo);
  const [previewText, setPreviewText] = useState("Your idea");

  return <main className="storefront-home">
    <HeroCarousel/>

    <section className="category-shortcut-section"><div className="wrap"><CategoryShortcuts categories={categories} products={products}/></div></section>

    <div className="wrap catalogue-entry"><Link href="/catalogue">Explore the full catalogue <ArrowRight size={16}/></Link></div>

    <section className="storefront-benefits" aria-label="Printing services"><div className="wrap">{[{icon:Pencil,title:"Custom Design",text:"Your idea, our design"},{icon:PackageCheck,title:"Bulk Orders",text:"Quantity pricing"},{icon:Truck,title:"Delivery",text:"Calculated at checkout"},{icon:ShieldCheck,title:"Secure Artwork",text:"Protected uploads"},{icon:Headphones,title:"Dedicated Support",text:"We're here to help"}].map(({icon:Icon,title,text})=><div key={title}><Icon/><span><strong>{title}</strong><small>{text}</small></span></div>)}</div></section>

    <section className="section bestseller-section" id="products"><div className="wrap"><div className="section-heading"><div><h2>{demoOnly ? "Catalogue previews" : "Popular Products"}</h2><p>{demoOnly ? "Example items only. Not available to purchase." : "Personalized products, ready for your ideas."}</p></div><Link prefetch={false} className="text-link" href="/shop">View All <ArrowRight/></Link></div>{displayed.length ? <div className="product-grid reference-products">{displayed.map((product) => <ProductCard product={product} key={product.id}/>)}</div> : <div className="empty-state catalogue-unavailable"><PackageCheck aria-hidden="true"/><h3>The product catalogue is taking a little longer.</h3><p>Products are being prepared. You can still explore printing ideas and read about customisation.</p><Link className="btn btn-secondary" href="/catalogue">Explore printing ideas <ArrowRight size={16}/></Link></div>}</div></section>

    <section className="wrap reference-promotions" aria-label="Design assistance and bulk orders"><article className="design-promotion"><div><h2>Need a Unique Design?</h2><p>Don’t have a design? Share your idea and we’ll help bring it to life.</p><Link prefetch={false} className="btn btn-primary" href="/quotes/new?design=service">Share Your Idea <ArrowRight/></Link></div><Palette aria-hidden="true"/></article><article className="bulk-promotion"><div><h2>Bulk Orders for Institutions</h2><p>Printing for schools, colleges, coaching centres and businesses.</p><Link prefetch={false} className="btn btn-primary" href="/quotes/new">Get a Quote <ArrowRight/></Link></div><div className="promotion-product"><ProductImage src={products.find(product=>product.preview_kind==="shirt")?.media[0]?.url ?? "/images/products/optimized/shirt.webp"} alt={products.find(product=>product.preview_kind==="shirt")?.name ?? "Institutional printing"} crop={products.find(product=>product.preview_kind==="shirt")?.media[0]?.crop}/></div></article></section>

    <section className="section home-solutions"><div className="wrap"><div className="section-heading"><div><span className="kicker">Print for every brief</span><h2>More ways to make it yours.</h2></div></div><div className="home-solution-grid">
      <Link prefetch={false} href="/bulk"><Building2/><span><small>Teams and organisations</small><h3>Bulk Order Solutions</h3><p>Build a mixed-product quote or explore quantity-priced products.</p></span><ArrowRight/></Link>
      <Link prefetch={false} href="/bulk/corporate"><PackageCheck/><span><small>For your brand</small><h3>Corporate Merchandise</h3><p>Coordinate apparel, drinkware, identity and print.</p></span><ArrowRight/></Link>
      <Link prefetch={false} href="/personalised-gifts"><Gift/><span><small>For meaningful moments</small><h3>Custom Gift Ideas</h3><p>Add a name, photo or message to useful gifts.</p></span><ArrowRight/></Link>
      <Link prefetch={false} href="/bulk/schools-colleges"><GraduationCap/><span><small>For institutions</small><h3>Schools & Colleges</h3><p>Plan identity, events and campus merchandise.</p></span><ArrowRight/></Link>
    </div>{solutions.length > 0 && <p className="live-solution-note">{solutions.length} configured bulk solutions are available.</p>}{collections.length > 0 && <p className="live-solution-note">Browse {collections.length} curated gift and organisation collections.</p>}</div></section>

    <section className="section design-entry" id="personalize"><div className="wrap design-entry-grid"><div><span className="kicker">Design Your Own</span><h2>See your idea take shape.</h2><p>Add text now, or open a supported product to upload artwork, position layers and save the design.</p><label className="field-label" htmlFor="home-design-text">Preview text</label><input id="home-design-text" className="field" maxLength={36} value={previewText} onChange={(event) => setPreviewText(event.target.value)}/><div className="button-row"><Link prefetch={false} className="btn btn-primary" href={customisable ? `/products/${customisable.slug}/customize` : "/shop"}>{customisable ? "Open customisation studio" : "Explore available products"}</Link><Link prefetch={false} className="btn btn-secondary" href="/quotes/new?design=service">Don&apos;t Have a Design? Share Your Idea</Link></div></div><div className="design-entry-preview"><Palette/><div className="design-preview-product"><ProductImage src={previewProduct?.media[0]?.url ?? "/images/products/optimized/shirt.webp"} alt={previewProduct?.name ?? "Custom product preview"} crop={previewProduct?.media[0]?.crop}/><strong>{previewText}</strong></div><small>Illustrative preview. Final placement depends on your chosen product.</small></div></div></section>

    <section className="section how-it-works" aria-labelledby="how-it-works-title"><div className="wrap"><div className="section-heading"><div><span className="kicker">How it works</span><h2 id="how-it-works-title">From idea to print.</h2></div></div><ol><li><span>01</span><h3>Explore</h3><p>Find a collection or available product that fits your idea.</p></li><li><span>02</span><h3>Personalise</h3><p>Use the available product tools or share a design brief.</p></li><li><span>03</span><h3>Review</h3><p>Check the options and current availability before confirming a request.</p></li></ol><Link className="text-link" href="/catalogue">Explore the catalogue <ArrowRight size={16}/></Link></div></section>

    <HelpFaq/>
  </main>;
}
