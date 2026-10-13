import { AccountTokenFlow } from "@/components/account/account-token-flow";
import { LimitedLaunchNotice } from "@/components/limited-launch-notice";

export default function ForgotPasswordPage() {
  if (process.env.NEXT_PUBLIC_LIMITED_LAUNCH === "true") return <LimitedLaunchNotice/>;
  return <main className="account-route section"><div className="wrap"><AccountTokenFlow mode="forgot"/></div></main>;
}
