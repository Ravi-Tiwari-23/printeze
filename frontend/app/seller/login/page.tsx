import { SellerAuth } from "@/components/seller/seller-auth";

export default function SellerLoginPage() {
  return <main className="account-route section"><div className="wrap seller-login-grid"><aside className="seller-login-intro"><span className="kicker">For print businesses</span><h2>Your separate seller workspace.</h2><p>Sign in to manage your products, orders and print jobs. Customer accounts use a different sign-in.</p><ol><li>Manage your approved catalogue</li><li>Review assigned orders</li><li>Track production work</li></ol></aside><SellerAuth mode="login"/></div></main>;
}
