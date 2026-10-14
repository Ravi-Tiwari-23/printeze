import type { Metadata } from "next";
import { HelpCenter } from "@/components/support/help-center";

export const metadata: Metadata = { title: "Help & Support", description: "Get product, design, order and seller support from Printezy.shop." };

export default function HelpPage() {
  return <HelpCenter/>;
}
