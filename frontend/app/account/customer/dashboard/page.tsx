import { CustomerAuth } from "@/components/account/customer-auth";
import { SavedDesigns } from "@/components/account/saved-designs";

export default function CustomerDashboardPage() {
  return <main className="account-route section"><div className="wrap"><CustomerAuth mode="dashboard"/><SavedDesigns designs={[]} /></div></main>;
}
