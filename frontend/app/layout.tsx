import type { Metadata } from "next";
import "./globals.css";
import "./storefront.css";
import "./commerce-polish.css";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { AnnouncementBar } from "@/components/home/announcement-bar";
import { SupportLauncher } from "@/components/support/launcher";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "https://printezy.shop"),
  title: { default: "Printezy.shop | Your ideas, our prints", template: "%s | Printezy.shop" },
  description: "Personalised products, gifts and printing made easy with Printezy.shop.",
  openGraph: { title: "Printezy.shop", description: "Your ideas. Our print.", type: "website", images: ["/opengraph-image"] },
  twitter: { card: "summary_large_image" },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  const organisation = { "@context": "https://schema.org", "@type": "Organization", name: "Printezy.shop", url: process.env.NEXT_PUBLIC_SITE_URL ?? "https://printezy.shop", logo: `${process.env.NEXT_PUBLIC_SITE_URL ?? "https://printezy.shop"}/brand/printezy-logo.svg` };
  return <html lang="en"><body><script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(organisation).replace(/</g, "\\u003c") }}/><a className="skip-link" href="#storefront-content">Skip to content</a><AnnouncementBar/><SiteHeader />{process.env.NEXT_PUBLIC_LIMITED_LAUNCH === "true" && <aside className="launch-notice" role="status"><p className="wrap"><strong>Limited launch</strong> — browse and customize products. Online checkout, new accounts and email recovery are temporarily unavailable.</p></aside>}<div id="storefront-content" tabIndex={-1}>{children}</div><SiteFooter /><SupportLauncher/></body></html>;
}
