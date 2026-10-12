"use client";

import { FormEvent, useState } from "react";
import { authRequest } from "@/lib/auth-api";

type Props = { mode: "verify" | "forgot" | "reset"; token?: string };

export function AccountTokenFlow({ mode, token = "" }: Props) {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget));
    const path = mode === "verify" ? "/auth/verify" : mode === "forgot" ? "/auth/password/forgot" : "/auth/password/reset";
    setBusy(true);
    setMessage("");
    try {
      await authRequest(path, { method: "POST", body: JSON.stringify({ ...form, token }) });
      setMessage(mode === "verify" ? "Email verified. You can continue to your account." : mode === "forgot" ? "If that email exists, a reset link has been queued." : "Password updated. You can sign in now.");
    } catch (error) {
      setMessage((error as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function resend() {
    try {
      await authRequest("/auth/verification/resend", { method: "POST" });
      setMessage("A new verification email has been queued.");
    } catch (error) {
      setMessage((error as Error).message);
    }
  }

  const title = mode === "verify" ? "Verify your email" : mode === "forgot" ? "Forgot your password?" : "Choose a new password";
  return <div className="account-route-card"><span className="kicker">Secure account access</span><h1>{title}</h1><form className="auth-form" onSubmit={submit}>{mode === "forgot" && <label className="field-label">Email address<input className="field" name="email" type="email" required/></label>}{mode === "reset" && <><label className="field-label">New password<input className="field" name="new_password" type="password" minLength={12} required/></label><label className="field-label">Confirm password<input className="field" name="confirm_password" type="password" minLength={12} required/></label></>}<button className="btn btn-primary" disabled={busy || (mode !== "forgot" && !token)}>{busy ? "Please wait…" : mode === "verify" ? "Verify email address" : mode === "forgot" ? "Send password reset email" : "Reset password"}</button></form>{mode === "verify" && <button type="button" className="btn btn-secondary" onClick={() => void resend()}>Resend verification email</button>}{message && <p role="status">{message}</p>}</div>;
}
