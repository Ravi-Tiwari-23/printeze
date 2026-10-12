import Link from "next/link";
import { NotificationCenter } from "@/components/notification-center";

export default function AccountPage() {
  return (
    <main className="account-route section">
      <div className="wrap">
        <span className="kicker">Your Printezy.shop account</span>
        <h1>Choose how you use Printezy.shop.</h1>
        <p className="account-route-lead">Customers manage orders and designs. Sellers manage products and print work through a separate, protected portal.</p>
      <NotificationCenter />
      <div className="account-choice-grid">
          <section className="account-choice">
            <h2>Customer account</h2>
            <p>Save custom designs, manage delivery details, track orders and keep your wishlist together.</p>
            <div className="route-actions"><Link className="btn btn-primary" href="/account/customer/login">Customer sign in</Link><Link className="btn btn-secondary" href="/account/customer/register">Create customer account</Link></div>
          </section>
          <section className="account-choice">
            <h2>Seller portal</h2>
            <p>Register your print business, publish approved products and manage production jobs.</p>
            <div className="route-actions"><Link className="btn btn-primary" href="/seller/login">Seller sign in</Link><Link className="btn btn-secondary" href="/seller/register">Register as a seller</Link></div>
          </section>
        </div>
      </div>
    </main>
  );
}
