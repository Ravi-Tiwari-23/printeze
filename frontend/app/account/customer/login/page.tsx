import Link from "next/link";
import { RouteShell } from "@/components/account/route-shell";

export default function CustomerLoginPage() {
  return <RouteShell eyebrow="Customer account" title="Customer sign in" description="Sign in to continue to your orders, saved designs and account details."><div className="route-actions"><Link className="btn btn-primary" href="/account/customer/dashboard">Continue to customer dashboard</Link><Link className="btn btn-secondary" href="/account/customer/register">Create customer account</Link></div></RouteShell>;
}
