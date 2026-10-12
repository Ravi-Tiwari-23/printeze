import Link from "next/link";
import type { ReactNode } from "react";
import { NotificationCenter } from "@/components/notification-center";

const sellerNavigation = [
  ["Overview", "/seller/dashboard"],
  ["Products", "/seller/products"],
  ["Add product", "/seller/products/new"],
  ["Orders", "/seller/orders"],
  ["Print jobs", "/seller/print-jobs"],
  ["Categories", "/seller/categories"],
  ["Storefront", "/seller/storefront"],
  ["Settings", "/seller/settings"],
] as const;

export function SellerShell({ children }: { children: ReactNode }) {
  return <main className="seller-shell">
    <aside className="seller-sidebar">
      <Link className="seller-brand" href="/seller/dashboard">Printezy.shop Seller</Link>
      <nav className="seller-desktop-nav" aria-label="Seller portal">{sellerNavigation.map(([label, href]) => <Link key={href} href={href}>{label}</Link>)}</nav>
      <details className="seller-mobile-nav"><summary>Seller menu</summary><nav aria-label="Seller mobile portal">{sellerNavigation.map(([label, href]) => <Link key={href} href={href}>{label}</Link>)}</nav></details>
      <Link className="btn btn-outline-light" href="/">View marketplace</Link>
    </aside>
    <section className="seller-content"><NotificationCenter />{children}</section>
  </main>;
}
