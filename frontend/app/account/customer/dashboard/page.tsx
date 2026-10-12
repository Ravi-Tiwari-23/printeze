import { CustomerAuth } from "@/components/account/customer-auth";
import { SavedDesigns } from "@/components/account/saved-designs";
import Link from "next/link";

export default function CustomerDashboardPage() {
  return <main className="account-route section" aria-label="Customer account dashboard"><div className="wrap"><CustomerAuth mode="dashboard"/><nav className="route-actions" aria-label="Customer account sections"><Link className="btn btn-primary" href="/account/orders">Track your orders</Link></nav><SavedDesigns designs={[]} /></div></main>;
}
