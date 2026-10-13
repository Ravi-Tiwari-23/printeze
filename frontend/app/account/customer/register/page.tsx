import { CustomerAuth } from "@/components/account/customer-auth";
import { LimitedLaunchNotice } from "@/components/limited-launch-notice";

export default function CustomerRegisterPage() {
  if (process.env.NEXT_PUBLIC_LIMITED_LAUNCH === "true") return <LimitedLaunchNotice/>;
  return <main className="account-route section"><div className="wrap"><CustomerAuth mode="register"/></div></main>;
}
