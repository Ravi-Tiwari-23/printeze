"use client";

import Image from "next/image";
import Link from "next/link";
import { useState } from "react";
import { ArrowRight, Building2, CheckCircle2, Gift, GraduationCap, PackageCheck, Palette, ShieldCheck } from "lucide-react";
import { CategoryShortcuts } from "@/components/home/category-shortcuts";
import { HelpFaq } from "@/components/home/help-faq";
import { ProductCard } from "@/components/product-card";
import { ProductImage } from "@/components/product-image";
import type { BulkSolution, Category, Collection, Product } from "@/lib/types";

export function HomePage({ products, categories, collections, solutions }: { products: Product[]; categories: Category[]; collections: Collection[]; solutions: BulkSolution[] }) {
  const featured = products.filter((product) => product.featured).slice(0, 8);
  const promoted = featured[0] ?? products[0];
  const customisable = products.find((product) => product.customizable) ?? promoted;
  const [previewText, setPreviewText] = useState("Your idea");

  return <main className="storefront-home">
    <section className="reference-hero">
      <div className="wrap reference-hero-grid">
        <div className="reference-hero-main">
          <div className="reference-hero-copy"><span className="hero-kicker">Custom print, thoughtfully made</span><h1><span>Your Ideas</span><strong>Our Prints</strong></h1><p>Personalised T-shirts, mugs, gifts, ID cards, corporate merchandise and more. Design, preview and order with ease.</p><div className="button-row"><Link className="btn btn-primary" href={customisable ? `/products/${customisable.slug}/customize` : "/shop"}>Start Customising <ArrowRight/></Link><Link className="btn btn-secondary" href="/shop">Shop All Products</Link></div></div>
          <div className="reference-hero-image"><Image src="/images/hero-products.png" alt="Customisable T-shirt, mug, cap, ID card and branded merchandise" fill priority sizes="(max-width: 800px) 100vw, 62vw"/></div>
        </div>
        <aside className="hero-promotions" aria-label="Featured product">{promoted ? <><div><small>Featured custom product</small><h2>{promoted.name}</h2><p>From ₹{Number(promoted.starting_price).toLocaleString("en-IN")}</p><Link href={`/products/${promoted.slug}`}>View product <ArrowRight/></Link></div><div className="hero-promo-photo"><ProductImage src={promoted.media[0]?.url} alt={promoted.media[0]?.alt ?? `${promoted.name} image unavailable`} crop={promoted.media[0]?.crop}/></div></> : <div className="hero-promo-empty"><h2>Made for your next idea.</h2><p>Products are being prepared. Please check back soon.</p></div>}</aside>
      </div>
      <div className="wrap service-promises"><span><CheckCircle2/> Preview before ordering</span><span><PackageCheck/> Single or bulk orders</span><span><ShieldCheck/> Secure artwork handling</span></div>
    </section>

    <section className="category-shortcut-section"><div className="wrap"><CategoryShortcuts categories={categories} products={products}/></div></section>

    <section className="section bestseller-section" id="products"><div className="wrap"><div className="section-heading"><div><span className="kicker">Popular starting points</span><h2>Bestselling Custom Products</h2><p>Featured products selected from the live catalogue.</p></div><Link className="text-link" href="/shop">View all <ArrowRight/></Link></div>{featured.length ? <div className="product-grid four-up">{featured.map((product) => <ProductCard product={product} key={product.id}/>)}</div> : <div className="empty-state">Products are being prepared. Please check back soon.</div>}</div></section>

    <section className="section home-solutions"><div className="wrap"><div className="section-heading"><div><span className="kicker">Print for every brief</span><h2>More ways to make it yours.</h2></div></div><div className="home-solution-grid">
      <Link href="/bulk"><Building2/><span><small>Teams and organisations</small><h3>Bulk Order Solutions</h3><p>Build a mixed-product quote or explore quantity-priced products.</p></span><ArrowRight/></Link>
      <Link href="/bulk/corporate"><PackageCheck/><span><small>For your brand</small><h3>Corporate Merchandise</h3><p>Coordinate apparel, drinkware, identity and print.</p></span><ArrowRight/></Link>
      <Link href="/personalised-gifts"><Gift/><span><small>For meaningful moments</small><h3>Custom Gift Ideas</h3><p>Add a name, photo or message to useful gifts.</p></span><ArrowRight/></Link>
      <Link href="/bulk/schools-colleges"><GraduationCap/><span><small>For institutions</small><h3>Schools & Colleges</h3><p>Plan identity, events and campus merchandise.</p></span><ArrowRight/></Link>
    </div>{solutions.length > 0 && <p className="live-solution-note">{solutions.length} configured bulk solutions are available.</p>}{collections.length > 0 && <p className="live-solution-note">Browse {collections.length} curated gift and organisation collections.</p>}</div></section>

    <section className="section design-entry" id="personalize"><div className="wrap design-entry-grid"><div><span className="kicker">Design Your Own</span><h2>See your idea take shape.</h2><p>Add text now, or open a supported product to upload artwork, position layers and save the design.</p><label className="field-label" htmlFor="home-design-text">Preview text</label><input id="home-design-text" className="field" maxLength={36} value={previewText} onChange={(event) => setPreviewText(event.target.value)}/><div className="button-row"><Link className="btn btn-primary" href={customisable ? `/products/${customisable.slug}/customize` : "/shop"}>Open customisation studio</Link><Link className="btn btn-secondary" href="/quotes/new?design=service">Don&apos;t Have a Design? Share Your Idea</Link></div></div><div className="design-entry-preview"><Palette/><div className="design-preview-product"><ProductImage src={customisable?.media[0]?.url} alt={customisable?.name ?? "Custom product preview"} crop={customisable?.media[0]?.crop}/><strong>{previewText}</strong></div><small>Browser preview for visualisation; print-ready artwork is stored separately.</small></div></div></section>

    <HelpFaq/>
  </main>;
}
