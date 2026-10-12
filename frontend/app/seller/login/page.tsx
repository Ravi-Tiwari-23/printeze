import Link from "next/link";
import { RouteShell } from "@/components/account/route-shell";

export default function SellerLoginPage() {
  return <RouteShell eyebrow="Printeze sellers" title="Seller sign in" description="Use the seller portal to manage approved listings, orders and print jobs."><div className="route-actions"><Link className="btn btn-primary" href="/seller/dashboard">Continue to seller dashboard</Link><Link className="btn btn-secondary" href="/seller/register">Register your print business</Link></div></RouteShell>;
}
