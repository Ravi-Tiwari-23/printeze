import type { Metadata } from "next";
import { HelpCenter } from "@/components/support/help-center";

export const metadata: Metadata = { title: "Help Center", description: "Find answers about Printezy orders, design, delivery, payment and printing, or contact support.", alternates: { canonical: "/help" } };

export default function HelpPage() {
  return <HelpCenter/>;
}
