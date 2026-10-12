import Link from "next/link";
import { Instagram, Facebook } from "lucide-react";
import { BrandLogo } from "@/components/brand-logo";

export function SiteFooter() {
  return <footer className="footer"><div className="wrap"><div className="footer-grid"><div><BrandLogo variant="dark"/><p>Personalised products and thoughtful printing, made simple from design to delivery.</p><a className="footer-support" href="mailto:support@printezy.shop">support@printezy.shop</a><div className="footer-social"><Instagram size={17}/><Facebook size={17}/></div></div><div><h4>Explore</h4><Link href="/shop">Shop all</Link><Link href="/personalised-gifts">Personalised gifts</Link><Link href="/bulk">Bulk orders</Link><Link href="/shop">New arrivals</Link></div><div><h4>Help</h4><Link href="/help">Help & Support</Link><Link href="/account/orders">Track your order</Link><Link href="/help#faq">FAQs</Link><a href="mailto:support@printezy.shop">Contact us</a></div><div><h4>For sellers</h4><Link href="/seller/register">Become a seller</Link><Link href="/seller/login">Seller login</Link><Link href="/bulk/corporate">Corporate printing</Link><Link href="/bulk/schools-colleges">Schools & colleges</Link></div></div><div className="footer-bottom"><span>© 2026 Printezy.shop. Made with care in India.</span><span>Privacy&nbsp;&nbsp;&nbsp; Terms</span></div></div></footer>;
}
