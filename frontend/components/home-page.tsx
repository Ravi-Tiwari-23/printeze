"use client";

import Image from "next/image";
import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowRight, Building2, Check, Gift, GraduationCap, Headphones, Palette, Sparkles, Upload, UserRound } from "lucide-react";
import { ProductCard } from "@/components/product-card";
import { ProductImage } from "@/components/product-image";
import type { BulkSolution, Collection, Product } from "@/lib/types";

const heroCopy = {
  personal: ["Make it personal.", "Create one-of-one products that feel unmistakably yours."],
  gift: ["Give them something theirs.", "Turn names, photos and shared moments into useful keepsakes."],
  business: ["Put your brand in good hands.", "Build coordinated print and merchandise for any size of team."],
};



export function HomePage({ products, collections, solutions }: { products: Product[]; collections: Collection[]; solutions: BulkSolution[] }) {
  const [intent, setIntent] = useState<keyof typeof heroCopy>("personal");
  const [name, setName] = useState("Priyanshu");
  const [kind, setKind] = useState<Product["preview_kind"]>("mug");
  const [font, setFont] = useState("Modern");
  const [color, setColor] = useState("#1c684d");
  const previewProduct = products.find(product => product.preview_kind === kind);
  const featured = products.filter(product => product.featured).slice(0, 8);
  const categories = useMemo(() => Array.from(new Map(products.map(product => [product.category_name, product])).values()).slice(0, 7), [products]);

  return <main>
    <section className="premium-hero">
      <div className="wrap premium-hero-grid">
        <div className="hero-content">
          <span className="eyebrow"><Sparkles size={14}/> Custom print, thoughtfully made</span>
          <h1>{heroCopy[intent][0]}</h1>
          <p>{heroCopy[intent][1]}</p>
          <div className="intent-tabs" role="tablist" aria-label="Shopping intent">
            {(["personal", "gift", "business"] as const).map(value => <button role="tab" aria-selected={intent === value} className={intent === value ? "active" : ""} key={value} onClick={() => setIntent(value)}>{value === "personal" ? "For Me" : value === "gift" ? "Gift Someone" : "For Business"}</button>)}
          </div>
          <div className="button-row"><Link className="btn btn-primary" href="/shop">Start customising <ArrowRight size={16}/></Link><Link className="btn btn-light" href="/bulk">Order in bulk</Link></div>
          <div className="trust-row"><span><Check size={14}/> Preview before ordering</span><span><Check size={14}/> One piece or thousands</span></div>
        </div>
        <div className="hero-photo"><Image src="/images/hero-products.png" alt="Custom T-shirt, mug, cap, ID card and branded merchandise" fill priority sizes="(max-width: 800px) 100vw, 55vw"/></div>
      </div>
    </section>

    <section className="section intent-section"><div className="wrap"><div className="section-heading"><div><span className="kicker">A shop that fits the brief</span><h2>How are you shopping today?</h2></div></div><div className="journey-grid">
      <Link href="/shop" className="journey-card journey-personal"><span className="journey-icon"><UserRound/></span><div><small>For yourself</small><h3>Create something uniquely yours.</h3><p>T-shirts, mugs, caps and everyday pieces made personal.</p><b>Shop for yourself <ArrowRight size={15}/></b></div></Link>
      <Link href="/personalised-gifts" className="journey-card journey-gift"><span className="journey-icon"><Gift/></span><div><small>Send a gift</small><h3>Make their moment feel considered.</h3><p>Useful, personal gifts for birthdays and shared milestones.</p><b>Find a gift <ArrowRight size={15}/></b></div></Link>
      <Link href="/bulk" className="journey-card journey-business"><span className="journey-icon"><Building2/></span><div><small>Bulk & business</small><h3>Bring every piece of your brand together.</h3><p>Merchandise, identity and print for teams and institutions.</p><b>Explore bulk ordering <ArrowRight size={15}/></b></div></Link>
    </div></div></section>

    <section className="section live-studio" id="personalize"><div className="wrap live-studio-grid"><div className="studio-copy"><span className="kicker">Make it yours</span><h2>See the idea take shape.</h2><p>Try a name, font and color. Your preview stays in the browser and updates as you type.</p><div className="preview-tabs">{Array.from(new Set(products.filter(p=>p.customizable).map(p=>p.preview_kind))).map(value => <button className={kind === value ? "active" : ""} key={value} onClick={() => setKind(value)}>{value === "id-card" ? "ID Card" : value === "shirt" ? "T-Shirt" : value[0].toUpperCase() + value.slice(1)}</button>)}</div><label className="field-label" htmlFor="home-preview-name">Your name or message</label><input id="home-preview-name" className="field" maxLength={36} value={name} onChange={event => setName(event.target.value)}/><div className="studio-controls"><label>Font<select value={font} onChange={event => setFont(event.target.value)}><option>Modern</option><option>Classic</option><option>Handwritten</option><option>Bold</option></select></label><label>Text color<input aria-label="Text color" type="color" value={color} onChange={event => setColor(event.target.value)}/></label></div>{previewProduct && <Link className="btn btn-primary" href={`/shop/${previewProduct.slug}`}>Customise this product <ArrowRight size={16}/></Link>}</div><div className="studio-preview"><div className="print-area-label">Live preview · {font}</div><div className="home-photo-preview"><ProductImage src={previewProduct?.media[0]?.url} alt={previewProduct?.name??"Product preview"} crop={previewProduct?.media[0]?.crop}/><div className={`design-zone zone-${kind}`}><span style={{color,fontFamily:font==="Classic"?"Georgia":font==="Handwritten"?"cursive":"inherit",fontWeight:font==="Bold"?800:500}}>{name}</span></div></div><small>Preview for visualisation. Production artwork is stored separately.</small></div></div></section>

    <section className="section"><div className="wrap"><div className="section-heading"><div><span className="kicker">Featured products</span><h2>Find your next canvas.</h2><p>Made for you. Ready for your photo, logo or artwork.</p></div><Link className="text-link" href="/shop">View all products <ArrowRight size={15}/></Link></div><div className="product-grid four-up">{featured.map(product => <ProductCard product={product} key={product.id}/>)}</div></div></section>

    <section className="section editorial-section"><div className="wrap"><div className="section-heading"><div><span className="kicker">Shop by category</span><h2>Everything you can put your name on.</h2></div></div><div className="editorial-grid">{categories.map((product, index) => <Link className={`editorial-card editorial-${index % 5}`} key={product.category_name} href={`/shop?category=${encodeURIComponent(product.category_name)}`}><ProductImage src={product.media[0]?.url ?? "/images/products/mug.png"} alt={product.name} crop={product.media[0]?.crop} sizes="(max-width: 700px) 100vw, 40vw"/><span><small>{products.filter(item => item.category_name === product.category_name).length} products</small><strong>{product.category_name}</strong><b>Explore <ArrowRight size={14}/></b></span></Link>)}</div></div></section>

    <section className="section gifting-section"><div className="wrap"><div className="section-heading"><div><span className="kicker">Gifts made personal</span><h2>Shop the reason you’re celebrating.</h2><p>Choose an occasion or recipient, then add the details only you know.</p></div><Link className="text-link" href="/personalised-gifts">Explore all gifts <ArrowRight size={15}/></Link></div><div className="collection-row">{collections.filter(item => ["occasion", "recipient"].includes(item.kind)).map(item => <Link href={`/gifts/${item.slug}`} className="occasion-card" key={item.slug}><div>{item.image_url && <Image src={item.image_url} alt="" fill sizes="280px"/>}</div><span><strong>{item.name}</strong><small>{item.description}</small></span></Link>)}</div></div></section>

    <section className="bulk-home section"><div className="wrap"><div className="bulk-home-head"><span className="kicker light">Built for bigger plans</span><h2>From 25 team tees to 50,000 event flyers.</h2><p>Mix products, see data-driven tiers, upload final artwork or ask our design team to help.</p><div className="button-row"><Link href="/bulk" className="btn btn-coral">Explore bulk solutions</Link><Link href="/quotes/new" className="btn btn-outline-light">Build a quote</Link></div></div><div className="solution-grid">{solutions.slice(0, 4).map(solution => <Link href={`/bulk?solution=${solution.slug}`} className="solution-card" key={solution.slug}><small>{solution.audience}</small><h3>{solution.name}</h3><p>{solution.description}</p><ul>{solution.items.slice(0,4).map(item => <li key={item.name}>{item.name}</li>)}</ul><b>Customise kit <ArrowRight size={14}/></b></Link>)}</div></div></section>

    <section className="section"><div className="wrap"><div className="section-heading"><div><span className="kicker">Simple by design</span><h2>Your idea, ready to print.</h2></div></div><div className="how-grid"><div><span>01</span><Palette/><h3>Choose how to create</h3><p>Add text, upload artwork, or share an idea with our design team.</p></div><div><span>02</span><Upload/><h3>Preview and configure</h3><p>Select placement, variants, quantity, gifting and delivery details.</p></div><div><span>03</span><Check/><h3>Approve before production</h3><p>Design-service orders wait for your proof approval before production.</p></div><div><span>04</span><GraduationCap/><h3>Scale when needed</h3><p>The same customization system supports one gift or an institutional order.</p></div></div></div></section>

    <section className="support-strip"><div className="wrap"><Headphones/><div><strong>Need help choosing a product or preparing artwork?</strong><span>Talk to the Printeze team before you order.</span></div><Link href="/support">Get support <ArrowRight size={15}/></Link></div></section>
  </main>;
}
