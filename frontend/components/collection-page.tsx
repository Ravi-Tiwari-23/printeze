import Link from "next/link";
import { ArrowRight, Sparkles } from "lucide-react";
import { ProductCard } from "@/components/product-card";
import type { Product } from "@/lib/types";

export function CollectionPage({ eyebrow, title, description, products, bulk = false }: { eyebrow:string; title:string; description:string; products:Product[]; bulk?:boolean }) {
  return <main><section className="collection-hero"><div className="wrap"><span className="eyebrow"><Sparkles/> {eyebrow}</span><h1>{title}</h1><p>{description}</p><div className="button-row"><Link className="btn btn-primary" href="#collection">Explore products<ArrowRight/></Link>{bulk&&<Link className="btn btn-secondary" href="/quotes/new">Request a quote</Link>}</div></div></section><section className="wrap section" id="collection"><div className="section-heading"><div><span className="kicker">The collection</span><h2>Choose your starting point.</h2></div></div>{products.length?<div className="product-grid four-up">{products.map(product=><ProductCard product={product} key={product.id}/>)}</div>:<div className="empty-state">This collection is being prepared.</div>}</section></main>;
}
