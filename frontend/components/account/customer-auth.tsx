"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { authRequest, clearCsrf, customerAuthPayload } from "@/lib/auth-api";
import { syncGuestWishlist } from "@/lib/wishlist-api";

type Mode = "login" | "register" | "dashboard";

export function CustomerAuth({ mode }: { mode: Mode }) {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    const data = customerAuthPayload(new FormData(event.currentTarget), mode === "register");
    try {
      await authRequest(`/auth/customer/${mode}`, { method: "POST", body: JSON.stringify(data) });
      await syncGuestWishlist();
      window.location.assign("/account/dashboard");
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function logout() {
    try {
      await authRequest("/auth/customer/logout", { method: "POST" });
      clearCsrf();
      window.location.assign("/account/login");
    } catch (error) {
      setMessage((error as Error).message);
    }
  }

  if (mode === "dashboard") {
    return <div className="account-route-card"><span className="kicker">Customer account</span><h1>Your customer dashboard</h1><nav className="dashboard-link-grid" aria-label="Customer dashboard"><Link href="/account/dashboard#profile">Profile details</Link><Link href="/account/dashboard#addresses">Saved addresses</Link><Link href="/account/orders">My orders</Link><Link href="/account/designs">My custom designs</Link><Link href="/wishlist">Wishlist</Link><Link href="/account/orders">Order tracking</Link><Link href="/account/change-password">Change password</Link><button type="button" onClick={() => void logout()}>Logout</button></nav>{message && <p role="alert" className="form-error">{message}</p>}</div>;
  }

  const register = mode === "register";
  return <div className="account-route-card"><span className="kicker">Customer account</span><h1>{register ? "Create customer account" : "Customer sign in"}</h1><form className="auth-form" onSubmit={submit}>{register && <label className="field-label">Full name<input className="field" name="full_name" required minLength={2}/></label>}<label className="field-label">Email address<input className="field" name="email" type="email" required/></label>{register && <label className="field-label">Mobile number (optional)<input className="field" name="mobile" inputMode="tel"/></label>}<label className="field-label">Password<input className="field" name="password" type="password" required minLength={register ? 12 : 1}/></label>{register && <><label className="field-label">Confirm password<input className="field" name="confirm_password" type="password" required minLength={12}/></label><label className="check-label"><input name="accept_terms" type="checkbox" value="true" required/>I accept the Terms and Conditions</label></>}<button className="btn btn-primary" disabled={busy}>{busy ? "Please wait…" : register ? "Create account" : "Sign in"}</button>{message && <p role="alert" className="form-error">{message}</p>}</form><div className="route-actions">{register ? <Link href="/account/login">Already have an account?</Link> : <><Link href="/account/register">Create customer account</Link><Link href="/account/forgot-password">Forgot password?</Link></>}</div></div>;
}
