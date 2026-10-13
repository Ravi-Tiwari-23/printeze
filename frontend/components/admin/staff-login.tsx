"use client";
import { useState } from "react";
import { authRequest } from "@/lib/auth-api";

export function StaffLogin({destination="/admin/dashboard"}:{destination?:string}){
  const [message,setMessage]=useState(""),[busy,setBusy]=useState(false);
  return <main className="wrap section"><section className="account-route-card"><span className="kicker">Printezy.shop administration</span><h1>Staff sign in</h1><p>Use your staff account and the six-digit code from your authenticator.</p><form className="auth-form" onSubmit={async event=>{event.preventDefault();setBusy(true);setMessage("");const data=Object.fromEntries(new FormData(event.currentTarget));try{await authRequest("/admin/auth/login",{method:"POST",body:JSON.stringify(data)});window.location.assign(destination);}catch(error){setMessage((error as Error).message);}finally{setBusy(false);}}}><label>Email<input className="field" name="email" type="email" autoComplete="username" required/></label><label>Password<input className="field" name="password" type="password" autoComplete="current-password" required/></label><label>Authenticator code<input className="field" name="code" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} required/></label><button className="btn btn-primary" disabled={busy}>Sign in securely</button>{message&&<p className="form-error" role="alert">{message}</p>}</form></section></main>;
}
