"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { ChevronDown, Heart, Menu, PackageSearch, Search, ShoppingBag, UserRound, X } from "lucide-react";

const groups = [
  ["Clothing", [["T-Shirts", "/custom-t-shirts"], ["Polo T-Shirts", "/shop/custom-polo-t-shirt"], ["Caps", "/custom-caps"]]],
  ["Drinkware", [["Mugs", "/personalised-mugs"], ["Photo Mugs", "/shop/photo-mug"], ["Gift Sets", "/shop/personalized-gift-combo"]]],
  ["Business", [["ID Cards", "/id-card-printing"], ["Brochures", "/shop/tri-fold-brochure"], ["Flyers", "/pamphlet-printing"]]],
  ["Print", [["Magazines", "/magazine-printing"], ["Pamphlets", "/pamphlet-printing"], ["Bulk Solutions", "/bulk"]]],
] as const;

export function SiteHeader() {
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);
  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const query = new FormData(event.currentTarget).get("q")?.toString().trim();
    if (query) router.push(`/shop?q=${encodeURIComponent(query)}`);
  }
  return <header className="site-header">
    <div className="wrap nav-main"><Link className="brand" href="/">printeze<span>.</span><small>SHOP</small></Link>
      <form className="header-search" onSubmit={search}><Search size={18}/><input name="q" aria-label="Search products" placeholder="Search mugs, gifts, 500 T-shirts…"/><button>Search</button></form>
      <div className="nav-actions"><Link className="nav-icon desktop-action" href="/orders"><PackageSearch/><span>Track order</span></Link><Link className="nav-icon desktop-action" href="/account"><UserRound/><span>Account</span></Link><Link className="nav-icon desktop-action" href="/wishlist"><Heart/><span>Wishlist</span></Link><Link className="nav-icon cart-action" href="/cart" aria-label="Shopping cart"><ShoppingBag/><span>Cart</span></Link><button className="mobile-trigger" onClick={() => setMobileOpen(value => !value)} aria-expanded={mobileOpen} aria-label="Toggle navigation">{mobileOpen ? <X/> : <Menu/>}</button></div>
    </div>
    <nav className={`nav-categories ${mobileOpen ? "open" : ""}`} aria-label="Main navigation"><div className="wrap nav-category-inner">
      <div className="mega-trigger"><button>Products <ChevronDown size={14}/></button><div className="mega-menu">{groups.map(([heading, links]) => <div key={heading}><strong>{heading}</strong>{links.map(([label, href]) => <Link onClick={() => setMobileOpen(false)} href={href} key={label}>{label}</Link>)}</div>)}</div></div>
      <Link onClick={() => setMobileOpen(false)} href="/personalised-gifts">Personalised Gifts</Link><Link onClick={() => setMobileOpen(false)} href="/bulk">Business & Bulk</Link><Link onClick={() => setMobileOpen(false)} href="/bulk/corporate">Corporate</Link><Link onClick={() => setMobileOpen(false)} href="/bulk/schools-colleges">Schools & Colleges</Link><Link onClick={() => setMobileOpen(false)} href="/#personalize">Design Your Own</Link><Link onClick={() => setMobileOpen(false)} href="/support">Help & Support</Link>
    </div></nav>
  </header>;
}
