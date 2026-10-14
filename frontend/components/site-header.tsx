"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { Heart, Home, LayoutGrid, Menu, Search, ShoppingCart, UserRound, X } from "lucide-react";
import { BrandLogo } from "@/components/brand-logo";
import { GlobalSearch } from "@/components/global-search";
import { primaryNavigation } from "@/lib/storefront-navigation";
import { CART_UPDATED_EVENT, cartItemCount, WISHLIST_UPDATED_EVENT } from "@/lib/storefront-state";
import { getWishlistSnapshot } from "@/lib/wishlist-api";
import { API_BASE_URL } from "@/lib/api-config";
import { authRequest, clearCsrf, type AuthUser } from "@/lib/auth-api";

const api = API_BASE_URL;

export function SiteHeader() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [profile, setProfile] = useState<AuthUser | null>(null);
  const [accountOpen, setAccountOpen] = useState(false);
  const accountRef = useRef<HTMLDivElement>(null);
  const [wishlistCount, setWishlistCount] = useState(0);
  const [cartCount, setCartCount] = useState(0);

  useEffect(() => {
    const close = (event: KeyboardEvent) => { if (event.key === "Escape") { setMobileOpen(false); setAccountOpen(false); } };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);

  useEffect(() => {
    const closeOutside = (event: PointerEvent) => { if (!accountRef.current?.contains(event.target as Node)) setAccountOpen(false); };
    document.addEventListener("pointerdown", closeOutside);
    return () => document.removeEventListener("pointerdown", closeOutside);
  }, []);

  useEffect(() => {
    let mounted = true;
    authRequest<AuthUser>("/account/profile").then(user => {
      if (mounted && user.role.toLowerCase() === "customer") setProfile(user);
    }).catch(() => { if (mounted) setProfile(null); });
    return () => { mounted = false; };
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

  async function signOut() {
    try { await authRequest("/auth/customer/logout", { method: "POST" }); clearCsrf(); setProfile(null); setAccountOpen(false); window.location.assign("/"); }
    catch { window.location.assign("/account/dashboard"); }
  }

  return <header className="site-header">
    <div className="wrap nav-main">
      <button className="mobile-trigger" onClick={() => setMobileOpen((value) => !value)} aria-expanded={mobileOpen} aria-controls="storefront-navigation" aria-label="Toggle navigation">{mobileOpen ? <X/> : <Menu/>}</button>
      <BrandLogo/>
      <GlobalSearch onNavigate={() => setMobileOpen(false)}/>
      <div className="nav-actions">
        <Link prefetch={false} className="nav-icon count-action" href="/wishlist" aria-label={`Wishlist, ${wishlistCount} items`}><Heart/><span>Wishlist</span>{wishlistCount > 0 && <b>{wishlistCount}</b>}</Link>
        <Link prefetch={false} className="nav-icon count-action cart-action" href="/cart" aria-label={`Shopping cart, ${cartCount} items`}><ShoppingCart/><span>Cart</span>{cartCount > 0 && <b>{cartCount}</b>}</Link>
        <div className="account-nav desktop-action" ref={accountRef}><button className="nav-icon" type="button" aria-expanded={accountOpen} aria-controls="customer-account-menu" onClick={() => setAccountOpen(value => !value)}><UserRound/><span>{profile ? `Hi, ${profile.full_name.trim().split(/\s+/)[0]}` : "Account"}</span></button>{accountOpen && <nav id="customer-account-menu" className="account-dropdown" aria-label="Customer account" onClick={() => setAccountOpen(false)}>{profile ? <><Link href="/account/dashboard">Dashboard</Link><Link href="/account/orders">Orders</Link><Link href="/account/designs">Saved designs</Link><Link href="/wishlist">Wishlist</Link><Link href="/account/dashboard#addresses">Addresses</Link><Link href="/help">Help Center</Link><button type="button" onClick={() => void signOut()}>Sign out</button></> : <><Link href="/account/login">Sign in</Link><Link href="/account/register">Create account</Link></>}</nav>}</div>
      </div>
    </div>
    <nav id="storefront-navigation" className={`nav-categories ${mobileOpen ? "open" : ""}`} aria-label="Main navigation"><div className="wrap nav-category-inner">{primaryNavigation.map(item => <Link prefetch={false} className={item.href === "/shop" ? "all-products-link" : item.href === "/bulk" ? "bulk-orders-link" : ""} onClick={() => setMobileOpen(false)} href={item.href} key={item.label}>{item.label}</Link>)}</div></nav>
    <nav className="mobile-bottom-nav" aria-label="Mobile quick navigation"><Link prefetch={false} href="/"><Home/><span>Home</span></Link><Link prefetch={false} href="/catalogue"><LayoutGrid/><span>Categories</span></Link><button onClick={() => { setMobileOpen(false); window.scrollTo({top:0,behavior:"smooth"}); document.getElementById("storefront-search")?.focus(); }}><Search/><span>Search</span></button><Link prefetch={false} href={profile ? "/account/dashboard" : "/account/login"}><UserRound/><span>Account</span></Link></nav>
  </header>;
}
