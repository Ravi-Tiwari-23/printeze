"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { authRequest } from "@/lib/auth-api";

const categories = [
  ["t-shirts", "T-shirts"], ["polo-t-shirts", "Polo T-shirts"],
  ["formal-shirts", "Formal shirts"], ["hoodies", "Hoodies"],
  ["ceramic-mugs", "Ceramic mugs"], ["magic-mugs", "Magic mugs"],
  ["pamphlets", "Pamphlets"], ["flyers", "Flyers"], ["id-cards", "ID cards"],
];

export function SellerAuth({ mode }: { mode: "login" | "register" }) {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const register = mode === "register";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const payload: Record<string, unknown> = Object.fromEntries(form);
    if (register) {
      payload.category_slugs = form.getAll("category_slugs");
      payload.accept_seller_agreement = form.get("accept_seller_agreement") === "true";
      payload.gst_registered = form.has("gst_registered");
      if (!payload.gstin) payload.gstin = null;
      if (!payload.shop_logo_url) payload.shop_logo_url = null;
    }
    setBusy(true);
    setMessage("");
    try {
      await authRequest(`/auth/seller/${mode}`, { method: "POST", body: JSON.stringify(payload) });
      window.location.assign("/seller/dashboard");
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return <div className="account-route-card seller-auth"><span className="kicker">Printezy.shop sellers</span><h1>{register ? "Register your print business" : "Seller sign in"}</h1><p>{register ? "Create a seller profile for review. GSTIN is optional during registration." : "Sign in to your separate seller workspace."}</p><form className="auth-form" onSubmit={submit}>{register && <><label className="field-label">Owner / full name<input className="field" name="owner_name" required/></label></>}<label className="field-label">Email address<input className="field" name="email" type="email" required/></label>{register && <label className="field-label">Mobile number<input className="field" name="mobile" required/></label>}<label className="field-label">Password<input className="field" name="password" type="password" required minLength={register ? 12 : 1}/></label>{register && <><label className="field-label">Confirm password<input className="field" name="confirm_password" type="password" required minLength={12}/></label><label className="field-label">Shop name<input className="field" name="shop_name" required/></label><label className="field-label full">Shop description<textarea className="field textarea" name="shop_description" required minLength={10}/></label><label className="field-label full">Shop address<textarea className="field textarea short" name="shop_address" required/></label><label className="field-label">City<input className="field" name="city" required/></label><label className="field-label">State<input className="field" name="state" required/></label><label className="field-label">PIN code<input className="field" name="pin_code" inputMode="numeric" pattern="[0-9]{6}" required/></label><label className="field-label">Shop logo URL (optional)<input className="field" name="shop_logo_url" type="url"/></label><label className="field-label">Years of experience<select className="field" name="years_experience" required><option value="LESS_THAN_1">Less than 1 year</option><option value="YEARS_1_2">1–2 years</option><option value="YEARS_3_5">3–5 years</option><option value="YEARS_6_10">6–10 years</option><option value="MORE_THAN_10">More than 10 years</option></select></label><label className="field-label">Business type<input className="field" name="business_type" required/></label><label className="field-label">GSTIN (optional)<input className="field" name="gstin" maxLength={15}/></label><label className="check-label"><input type="checkbox" name="gst_registered"/>GST registered</label><fieldset className="seller-category-field"><legend>Product categories</legend>{categories.map(([value,label])=><label className="check-label" key={value}><input type="checkbox" name="category_slugs" value={value}/>{label}</label>)}</fieldset><label className="check-label"><input type="checkbox" name="accept_seller_agreement" value="true" required/>I accept the Seller Agreement</label></>}<button className="btn btn-primary" disabled={busy}>{busy ? "Please wait…" : register ? "Submit seller registration" : "Seller sign in"}</button>{message && <p className="form-error" role="alert">{message}</p>}</form><div className="route-actions">{register ? <Link href="/seller/login">Already registered?</Link> : <Link href="/seller/register">Register your print business</Link>}<Link href="/account/customer/login">Customer account</Link></div></div>;
}
