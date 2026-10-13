import { SellerAuth } from "@/components/seller/seller-auth";
import { LimitedLaunchNotice } from "@/components/limited-launch-notice";

export default function SellerRegisterPage() {
  if (process.env.NEXT_PUBLIC_LIMITED_LAUNCH === "true") return <LimitedLaunchNotice/>;
  return <main className="account-route section"><div className="wrap"><SellerAuth mode="register"/></div></main>;
}
