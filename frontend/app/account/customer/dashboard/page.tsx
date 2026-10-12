import Link from "next/link";
import { RouteShell } from "@/components/account/route-shell";

export default function CustomerDashboardPage() {
  return <RouteShell eyebrow="Customer account" title="Your customer dashboard" description="Access profile details, saved addresses, orders, custom designs, wishlist and tracking."><nav className="dashboard-link-grid" aria-label="Customer dashboard"><Link href="/orders">My orders and tracking</Link><Link href="/shop">My custom designs</Link><Link href="/wishlist">Wishlist</Link><Link href="/account">Account settings</Link></nav></RouteShell>;
}
