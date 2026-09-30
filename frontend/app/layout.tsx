import type { Metadata } from "next";
import "./globals.css";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "https://shop.printeze.in"),
  title: { default: "Printeze Shop | Make it yours", template: "%s | Printeze Shop" },
  description: "Thoughtfully printed, made personal. Custom gifts, apparel and print for people and teams.",
  openGraph: { title: "Printeze Shop", description: "Create something yours with custom printing.", type: "website" },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><div className="topbar">One gift, a full team or an entire event <span aria-hidden="true">✦</span> Designed and printed with care in India</div><SiteHeader />{children}<SiteFooter /></body></html>;
}
