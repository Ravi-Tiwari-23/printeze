import type { Metadata } from "next";
import Link from "next/link";
export const metadata: Metadata = { title: "Privacy Policy", robots: { index: false, follow: false } };
export default function PrivacyPolicyPage() { return <main className="wrap section legal-notice"><h1>Privacy Policy</h1><p>The official Privacy Policy has not yet been supplied for publication. Please contact the Printezy team before sharing personal information if you need details about data handling.</p><Link className="btn btn-secondary" href="/help">Contact Us</Link></main>; }
