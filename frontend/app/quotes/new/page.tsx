import type { Metadata } from "next";
import { getProducts } from "@/lib/api";
import { QuoteForm } from "@/components/quote-form";

export const metadata: Metadata = {title:"Request a bulk quote",description:"Get custom print pricing for your school, institution, business or event."};
export const dynamic = "force-dynamic";
export default async function NewQuotePage() {
  const products = await getProducts();
  return <main className="wrap section"><div style={{maxWidth:680,marginBottom:25}}><span className="eyebrow">For your organization</span><h1 style={{font:"800 42px Manrope",letterSpacing:"-2px",margin:"16px 0 10px"}}>Let’s make something together.</h1><p style={{color:"#71817b",lineHeight:1.7}}>Tell us what you’re planning. Our print team will review the details and get back to you with a tailored quote.</p></div><QuoteForm products={products}/></main>;
}
