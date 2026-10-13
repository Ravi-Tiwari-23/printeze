import type { Metadata } from "next";
import { CheckoutFlow } from "@/components/checkout-flow";
import { LimitedLaunchNotice } from "@/components/limited-launch-notice";

export const metadata: Metadata = { title: "Checkout", robots: { index: false, follow: false } };

export default function CheckoutPage(){ return process.env.NEXT_PUBLIC_LIMITED_LAUNCH === "true" ? <LimitedLaunchNotice/> : <CheckoutFlow/>; }
