import Link from "next/link";
import { RouteShell } from "@/components/account/route-shell";

export default function SellerProductsPage() {
  return <RouteShell eyebrow="Seller portal" title="My products" description="Manage category-specific product listings from one workspace."><div className="route-actions"><Link className="btn btn-primary" href="/seller/products/new">Add product</Link><Link className="btn btn-secondary" href="/seller/dashboard">Dashboard</Link></div></RouteShell>;
}
