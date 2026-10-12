import Link from "next/link";
import { RouteShell } from "@/components/account/route-shell";

export default function SellerRegisterPage() {
  return <RouteShell eyebrow="Sell with Printeze" title="Register your print business" description="Tell us about your shop, experience and manufacturing categories. GST registration is optional at registration."><div className="route-actions"><Link className="btn btn-primary" href="/seller/dashboard">Review seller workspace</Link><Link className="btn btn-secondary" href="/seller/login">Already registered?</Link></div></RouteShell>;
}
