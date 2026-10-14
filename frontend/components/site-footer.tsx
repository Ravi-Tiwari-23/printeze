import Link from "next/link";
import { BrandLogo } from "@/components/brand-logo";

const sections = [
  { title: "Shop", links: [["Catalogue", "/catalogue"], ["All products", "/shop"], ["Custom T-shirts", "/custom-t-shirts"], ["Personalised mugs", "/personalised-mugs"], ["Gift ideas", "/personalised-gifts"]] },
  { title: "Customer Care", links: [["Help Center", "/help"], ["Contact Us", "/help"], ["Track an order", "/account/orders"], ["Wishlist", "/wishlist"]] },
  { title: "For Business", links: [["Bulk Printing", "/bulk"], ["Corporate orders", "/bulk/corporate"], ["Seller Login", "/seller/login"], ["Become a Seller", "/seller/register"]] },
  { title: "Company", links: [["Privacy Policy", "/privacy-policy"], ["Terms", "/terms-and-conditions"]] },
] as const;

export function SiteFooter() {
  return <footer className="footer"><div className="wrap"><div className="footer-grid"><div className="footer-brand"><BrandLogo variant="dark"/><p>Custom printing and personalised gifting, from idea to finished product.</p><Link href="/help">Need help? Visit the Help Center</Link></div>{sections.map(section => <div key={section.title}><h2>{section.title}</h2>{section.links.map(([label, href]) => <Link prefetch={false} href={href} key={label}>{label}</Link>)}</div>)}</div><div className="footer-bottom"><span>© {new Date().getFullYear()} Printezy.shop</span><span>Custom printing and personalised gifts</span></div></div></footer>;
}
