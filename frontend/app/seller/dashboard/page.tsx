import Link from "next/link";
import { RouteShell } from "@/components/account/route-shell";

export default function SellerDashboardPage() {
  return <RouteShell eyebrow="Seller portal" title="Seller dashboard" description="Sign in to manage your shop, approved categories, products, orders and print jobs."><nav className="dashboard-link-grid" aria-label="Seller dashboard"><Link href="/seller/products">My products</Link><Link href="/seller/products/new">Add product</Link><Link href="/seller/orders">Orders</Link><Link href="/seller/login">Sign in to manage your shop</Link></nav></RouteShell>;
}
