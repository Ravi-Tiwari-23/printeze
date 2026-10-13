import type { Metadata } from "next";
import "./globals.css";
import "./storefront.css";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { AnnouncementBar } from "@/components/home/announcement-bar";
import { SupportLauncher } from "@/components/support/launcher";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "https://printezy.shop"),
  title: { default: "Printezy.shop | Your ideas, our prints", template: "%s | Printezy.shop" },
  description: "Personalised products, gifts and printing made easy with Printezy.shop.",
  openGraph: { title: "Printezy.shop", description: "Your ideas. Our prints.", type: "website" },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><AnnouncementBar/><SiteHeader />{process.env.NEXT_PUBLIC_LIMITED_LAUNCH === "true" && <aside className="wrap" role="status"><p>Limited launch: browse and customize products. Online checkout, new accounts and email recovery are temporarily unavailable.</p></aside>}{children}<SiteFooter /><SupportLauncher/></body></html>;
}
