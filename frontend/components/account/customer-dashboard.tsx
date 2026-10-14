"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { authRequest, clearCsrf, type AuthUser } from "@/lib/auth-api";

type Address = { id:string; label:string; recipient_name:string; phone:string; line1:string; line2:string; city:string; state:string; postcode:string; is_default:boolean };
type Counts = { orders:number; designs:number; wishlist:number };

export function CustomerDashboard() {
  const [profile, setProfile] = useState<AuthUser | null>(null);
  const [addresses, setAddresses] = useState<Address[]>([]);
  const [counts, setCounts] = useState<Counts>({ orders: 0, designs: 0, wishlist: 0 });
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const [user, addressData, orders, designs, wishlist] = await Promise.all([
        authRequest<AuthUser>("/account/profile"),
        authRequest<{items:Address[]}>("/account/addresses"),
        authRequest<{total:number}>("/account/orders"),
        authRequest<Array<unknown>>("/designs"),
        authRequest<{count:number}>("/account/wishlist"),
      ]);
      setProfile(user); setAddresses(addressData.items);
      setCounts({ orders: orders.total, designs: designs.length, wishlist: wishlist.count });
    } catch (error) { setMessage((error as Error).message); }
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setMessage("");
    try {
      const data = Object.fromEntries(new FormData(event.currentTarget));
      const updated = await authRequest<AuthUser>("/account/profile", { method: "PATCH", body: JSON.stringify(data) });
      setProfile(updated); setMessage("Profile updated.");
    } catch (error) { setMessage((error as Error).message); }
    finally { setBusy(false); }
  }

  async function addAddress(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setMessage("");
    try {
      const form = event.currentTarget;
      const raw = Object.fromEntries(new FormData(form));
      await authRequest("/account/addresses", { method: "POST", body: JSON.stringify({ ...raw, is_default: raw.is_default === "true" }) });
      form.reset(); await load(); setMessage("Address saved.");
    } catch (error) { setMessage((error as Error).message); }
    finally { setBusy(false); }
  }

  async function removeAddress(id: string) {
    setBusy(true); setMessage("");
    try { await authRequest(`/account/addresses/${id}`, { method: "DELETE" }); await load(); setMessage("Address removed."); }
    catch (error) { setMessage((error as Error).message); }
    finally { setBusy(false); }
  }

  async function logout() {
    setBusy(true);
    try { await authRequest("/auth/customer/logout", { method: "POST" }); clearCsrf(); window.location.assign("/account/login"); }
    catch (error) { setMessage((error as Error).message); setBusy(false); }
  }

  return <section className="account-dashboard">
    <header className="account-dashboard-head"><div><span className="kicker">Customer account</span><h1>{profile ? `Welcome, ${profile.full_name}` : "Your Printezy.shop dashboard"}</h1><p>Manage your details and keep every order, design and saved product together.</p></div><button className="btn btn-secondary" disabled={busy} onClick={() => void logout()}>Sign out</button></header>
    {message && <p className="account-message" role="status">{message}</p>}
    <nav className="account-summary-grid" aria-label="Customer account sections">
      <Link href="/account/orders"><strong>{counts.orders}</strong><span>Orders</span></Link>
      <Link href="/account/designs"><strong>{counts.designs}</strong><span>Saved designs</span></Link>
      <Link href="/wishlist"><strong>{counts.wishlist}</strong><span>Wishlist</span></Link>
      <a href="#addresses"><strong>{addresses.length}</strong><span>Addresses</span></a>
      <Link href="/account/support"><strong>Help</strong><span>Support requests</span></Link>
    </nav>
    <div className="account-dashboard-grid">
      <section className="account-panel" id="profile"><h2>Profile</h2><form className="auth-form" onSubmit={saveProfile}><label className="field-label">Full name<input className="field" name="full_name" required minLength={2} defaultValue={profile?.full_name ?? ""} key={`name-${profile?.full_name}`}/></label><label className="field-label">Mobile number<input className="field" name="mobile" defaultValue={profile?.mobile ?? ""} key={`mobile-${profile?.mobile}`}/></label><label className="field-label full">Email address<input className="field" value={profile?.email ?? ""} readOnly/></label><button className="btn btn-primary" disabled={busy || !profile}>Save profile</button><Link className="text-link" href="/account/change-password">Change password</Link></form></section>
      <section className="account-panel" id="addresses"><h2>Addresses</h2>{addresses.length ? <div className="address-list">{addresses.map((address) => <article key={address.id}><div><strong>{address.label}{address.is_default && <small>Default</small>}</strong><p>{address.recipient_name} · {address.phone}<br/>{address.line1}{address.line2 && `, ${address.line2}`}<br/>{address.city}, {address.state} {address.postcode}</p></div><button type="button" disabled={busy} onClick={() => void removeAddress(address.id)}>Remove</button></article>)}</div> : <p>No saved addresses yet.</p>}
        <details><summary>Add an address</summary><form className="auth-form" onSubmit={addAddress}><label className="field-label">Label<input className="field" name="label" required placeholder="Home or Work"/></label><label className="field-label">Recipient<input className="field" name="recipient_name" required/></label><label className="field-label">Phone<input className="field" name="phone" required minLength={7}/></label><label className="field-label full">Address line 1<input className="field" name="line1" required minLength={5}/></label><label className="field-label full">Address line 2<input className="field" name="line2"/></label><label className="field-label">City<input className="field" name="city" required/></label><label className="field-label">State<input className="field" name="state" required/></label><label className="field-label">PIN code<input className="field" name="postcode" inputMode="numeric" pattern="[0-9]{6}" required/></label><label className="check-label"><input type="checkbox" name="is_default" value="true"/>Use as default</label><button className="btn btn-primary" disabled={busy}>Save address</button></form></details>
      </section>
    </div>
  </section>;
}
