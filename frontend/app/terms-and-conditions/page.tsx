import type { Metadata } from "next";
import Link from "next/link";
export const metadata: Metadata = { title: "Terms and Conditions", robots: { index: false, follow: false } };
export default function TermsPage() { return <main className="wrap section legal-notice"><h1>Terms and Conditions</h1><p>The official Terms and Conditions have not yet been supplied for publication. Please contact the Printezy team for the applicable terms before creating an account or placing an order.</p><Link className="btn btn-secondary" href="/help">Contact Us</Link></main>; }
