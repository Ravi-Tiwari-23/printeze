"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { Heart, Home, LayoutGrid, Menu, Search, ShoppingCart, UserRound, X } from "lucide-react";
import { BrandLogo } from "@/components/brand-logo";
import { primaryNavigation } from "@/lib/storefront-navigation";
import { CART_UPDATED_EVENT, cartItemCount, WISHLIST_UPDATED_EVENT } from "@/lib/storefront-state";
import { getWishlistSnapshot } from "@/lib/wishlist-api";

const api = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export function SiteHeader() {
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [wishlistCount, setWishlistCount] = useState(0);
  const [cartCount, setCartCount] = useState(0);

  useEffect(() => {
    const close = (event: KeyboardEvent) => { if (event.key === "Escape") setMobileOpen(false); };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);

  const refreshCounts = useCallback(async () => {
    try { setWishlistCount((await getWishlistSnapshot()).ids.length); } catch { /* Keep the last known count. */ }
    const token = localStorage.getItem("printeze-cart-token");
    if (!token) { setCartCount(0); return; }
    try {
      const response = await fetch(`${api}/cart`, { credentials: "include", headers: { "X-Cart-Token": token } });
      if (response.ok) setCartCount(cartItemCount(await response.json()));
    } catch {
      // Preserve the last known count while the API is temporarily unavailable.
    }
  }, []);

  useEffect(() => {
    void refreshCounts();
    window.addEventListener(CART_UPDATED_EVENT, refreshCounts);
    window.addEventListener(WISHLIST_UPDATED_EVENT, refreshCounts);
    window.addEventListener("storage", refreshCounts);
    return () => {
      window.removeEventListener(CART_UPDATED_EVENT, refreshCounts);
      window.removeEventListener(WISHLIST_UPDATED_EVENT, refreshCounts);
      window.removeEventListener("storage", refreshCounts);
    };
  }, [refreshCounts]);

  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const query = new FormData(event.currentTarget).get("q")?.toString().trim();
    if (query) { setMobileOpen(false); router.push(`/shop?q=${encodeURIComponent(query)}`); }
  }

  return <header className="site-header">
    <div className="wrap nav-main">
      <button className="mobile-trigger" onClick={() => setMobileOpen((value) => !value)} aria-expanded={mobileOpen} aria-controls="storefront-navigation" aria-label="Toggle navigation">{mobileOpen ? <X/> : <Menu/>}</button>
      <BrandLogo/>
      <form className="header-search" role="search" onSubmit={search}><Search size={18}/><input id="storefront-search" name="q" aria-label="Search products" placeholder="Search for customized products…"/><button aria-label="Search"><Search size={20}/></button></form>
      <div className="nav-actions">
        <Link prefetch={false} className="nav-icon count-action" href="/wishlist" aria-label={`Wishlist, ${wishlistCount} items`}><Heart/><span>Wishlist</span>{wishlistCount > 0 && <b>{wishlistCount}</b>}</Link>
        <Link prefetch={false} className="nav-icon count-action cart-action" href="/cart" aria-label={`Shopping cart, ${cartCount} items`}><ShoppingCart/><span>Cart</span>{cartCount > 0 && <b>{cartCount}</b>}</Link>
        <Link prefetch={false} className="nav-icon desktop-action" href="/account"><UserRound/><span>Account</span></Link>
      </div>
    </div>
    <nav id="storefront-navigation" className={`nav-categories ${mobileOpen ? "open" : ""}`} aria-label="Main navigation"><div className="wrap nav-category-inner">{primaryNavigation.map((item, index) => <Link prefetch={false} className={index === 0 ? "all-products-link" : index === primaryNavigation.length - 1 ? "bulk-orders-link" : ""} onClick={() => setMobileOpen(false)} href={item.href} key={item.label}>{item.label}</Link>)}</div></nav>
    <nav className="mobile-bottom-nav" aria-label="Mobile quick navigation"><Link prefetch={false} href="/"><Home/><span>Home</span></Link><Link prefetch={false} href="/shop"><LayoutGrid/><span>Categories</span></Link><button onClick={() => { setMobileOpen(false); window.scrollTo({top:0,behavior:"smooth"}); document.getElementById("storefront-search")?.focus(); }}><Search/><span>Search</span></button><Link prefetch={false} href="/account"><UserRound/><span>Account</span></Link></nav>
  </header>;
}
