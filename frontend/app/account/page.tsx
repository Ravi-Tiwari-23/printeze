import Link from "next/link";

export default function AccountPage() {
  return (
    <main className="account-route section">
      <div className="wrap">
        <span className="kicker">Your Printezy.shop account</span>
        <h1>Welcome to Printezy</h1>
        <p className="account-route-lead">Manage your orders, designs, addresses and wishlist.</p>
      <div className="account-choice-grid account-customer-grid">
          <section className="account-choice">
            <h2>Your account</h2>
            <p>Save custom designs, manage delivery details, track orders and keep your wishlist together.</p>
            <div className="route-actions"><Link className="btn btn-primary" href="/account/login">Sign in</Link><Link className="btn btn-secondary" href="/account/register">Create account</Link></div>
          </section>
        </div>
      </div>
    </main>
  );
}
