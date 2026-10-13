"use client";
import {useCallback,useEffect,useState} from "react";
import {authRequest} from "@/lib/auth-api";
type Refund={id:string;order_id:string;amount:string;reason:string;status:string};
export function RefundControls({superAdmin}:{superAdmin:boolean}){
  const [rows,setRows]=useState<Refund[]>([]),[message,setMessage]=useState("");
  const load=useCallback(()=>authRequest<Refund[]>("/admin/control/refunds").then(setRows).catch(error=>setMessage((error as Error).message)),[]);
  useEffect(()=>{void load();},[load]);
  return <article className="account-panel"><h2>Refund authorizations</h2><p>Record and authorize full refunds for confirmed paid orders. Settlement is completed through the payment provider.</p><form className="auth-form" onSubmit={async event=>{event.preventDefault();const form=event.currentTarget;try{await authRequest("/admin/control/refunds",{method:"POST",body:JSON.stringify(Object.fromEntries(new FormData(form)))});await load();form.reset();setMessage("Refund request recorded.");}catch(error){setMessage((error as Error).message);}}}><label>Order ID<input className="field" name="order_id" required/></label><label>Reason<input className="field" name="reason" minLength={3} required/></label><button className="btn btn-primary">Request refund</button></form>{rows.map(row=><article key={row.id}><h3>{row.order_id}</h3><p>₹{row.amount} · {row.status} · {row.reason}</p>{superAdmin&&row.status==="REQUESTED"&&<button className="btn btn-secondary" onClick={async()=>{try{await authRequest(`/admin/control/refunds/${row.id}/authorize`,{method:"POST"});await load();setMessage("Refund authorized; payment provider settlement is pending.");}catch(error){setMessage((error as Error).message);}}}>Authorize refund</button>}</article>)}{message&&<p role="status">{message}</p>}</article>;
}
