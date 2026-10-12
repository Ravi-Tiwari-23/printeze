import Link from "next/link";
import { Headphones } from "lucide-react";

export const faqs = [
  ["Can I preview my design before ordering?", "Yes. Supported products provide an on-screen preview, while production artwork is stored separately at print-ready dimensions."],
  ["Can I order in bulk?", "Yes. Eligible products show quantity pricing, and larger or mixed requirements can be submitted as a quote."],
  ["What if I do not have a finished design?", "Share your idea through Design Your Own and request design support before production."],
];

export function HelpFaq() {
  return <section className="section home-help" id="faq"><div className="wrap home-help-grid"><div><span className="kicker">Frequently Asked Questions</span><h2>Helpful answers before you print.</h2>{faqs.map(([question, answer]) => <details key={question}><summary>{question}</summary><p>{answer}</p></details>)}</div><aside><Headphones/><h2>Help & Support</h2><p>Need help choosing a product, preparing artwork, or understanding an order?</p><Link className="btn btn-primary" href="/help">View support options</Link><a href="mailto:support@printezy.shop">support@printezy.shop</a></aside></div></section>;
}
