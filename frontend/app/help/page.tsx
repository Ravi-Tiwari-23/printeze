import type { Metadata } from "next";
import Link from "next/link";
import { HelpFaq } from "@/components/home/help-faq";

export const metadata: Metadata = { title: "Help & Support", description: "Get product, design, order and seller support from Printezy.shop." };

export default function HelpPage() {
  return <main><section className="help-hero"><div className="wrap"><span className="kicker">Printezy.shop support</span><h1>How can we help?</h1><p>Find answers, get order help, or contact the team about products and custom artwork.</p><div className="button-row"><Link className="btn btn-primary" href="/support/chat">Live Chat</Link><a className="btn btn-primary" href="mailto:support@printezy.shop">Email support</a><Link className="btn btn-secondary" href="/account/orders">My orders</Link></div></div></section><HelpFaq/></main>;
}
