import Link from "next/link";
import { RouteShell } from "@/components/account/route-shell";

export default function CustomerRegisterPage() {
  return <RouteShell eyebrow="Join Printeze" title="Create customer account" description="Create a simple customer profile for saved designs, checkout and order tracking."><div className="route-actions"><Link className="btn btn-primary" href="/account/customer/dashboard">Continue to customer dashboard</Link><Link className="btn btn-secondary" href="/account/customer/login">Already registered?</Link></div></RouteShell>;
}
