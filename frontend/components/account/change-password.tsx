"use client";
import { FormEvent, useState } from "react";
import { authRequest, clearCsrf } from "@/lib/auth-api";
export function ChangePassword() {
  const [message, setMessage] = useState(""); const [busy, setBusy] = useState(false);
  async function submit(event:FormEvent<HTMLFormElement>) { event.preventDefault(); setBusy(true); setMessage(""); try { const data=Object.fromEntries(new FormData(event.currentTarget)); await authRequest("/auth/customer/password", {method:"POST",body:JSON.stringify(data)}); clearCsrf(); setMessage("Password changed. Please sign in again."); } catch(error) { setMessage((error as Error).message); } finally { setBusy(false); } }
  return <section className="account-route-card"><span className="kicker">Account security</span><h1>Change password</h1><form className="auth-form" onSubmit={submit}><label className="field-label">Current password<input className="field" type="password" name="current_password" required/></label><label className="field-label">New password<input className="field" type="password" name="new_password" required minLength={12}/></label><label className="field-label">Confirm password<input className="field" type="password" name="confirm_password" required minLength={12}/></label><button className="btn btn-primary" disabled={busy}>Update password</button></form>{message && <p role="status">{message}</p>}</section>;
}
