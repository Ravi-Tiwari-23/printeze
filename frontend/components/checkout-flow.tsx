"use client";

import Link from "next/link";
import { ArrowLeft, ArrowRight, Check, CreditCard, MapPin, PackageCheck } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";

import { cartRequest } from "@/lib/cart-api";
import { authRequest, type AuthUser } from "@/lib/auth-api";
import { ProductImage } from "@/components/product-image";
import type { ImageCrop } from "@/lib/types";

type CheckoutCart = { items: { id:string; name:string; quantity:number; unit_price:number; media:{url:string;alt:string;crop?:ImageCrop}[]; customization:{customization_mode?:string} }[]; total:number };
const steps = ["Address", "Delivery", "Payment", "Review"];

export function CheckoutFlow() {
  const [step, setStep] = useState(0);
  const [cart, setCart] = useState<CheckoutCart | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [order, setOrder] = useState<{id:string;status:string;total:number;payment_intent?:{provider:string;status:string;development_only:boolean}}|null>(null);
  const [customer, setCustomer] = useState({name:"", email:"", phone:"", address:"", city:"", postcode:""});
  useEffect(() => {
    void Promise.all([
      cartRequest<CheckoutCart>("/cart/claim", {method:"POST"}),
      authRequest<AuthUser>("/account/profile"),
      authRequest<{items:Array<{recipient_name:string;phone:string;line1:string;line2:string;city:string;postcode:string;is_default:boolean}>}>("/account/addresses"),
    ]).then(([claimedCart, profile, addresses]) => {
      setCart(claimedCart);
      const address = addresses.items.find((item) => item.is_default) ?? addresses.items[0];
      setCustomer({ name: address?.recipient_name ?? profile.full_name, email: profile.email, phone: address?.phone ?? profile.mobile ?? "", address: address ? [address.line1,address.line2].filter(Boolean).join(", ") : "", city: address?.city ?? "", postcode: address?.postcode ?? "" });
    }).catch(reason => setError((reason as Error).message));
  }, []);
  function update(key:keyof typeof customer, value:string) { setCustomer(current => ({...current, [key]:value})); }
  function addressSubmit(event:FormEvent) { event.preventDefault(); setStep(1); }
  async function createOrder() {
    setBusy(true); setError("");
    try { setOrder(await cartRequest("/orders", {method:"POST", body:JSON.stringify(customer)})); setStep(3); }
    catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }
  if (!cart && !error) return <main className="wrap section"><div className="empty-state" role="status">Checking your cart and prices…</div></main>;
  if (error && !cart) return <main className="wrap section"><div className="empty-state" role="alert">{error}<div><Link className="btn btn-primary" href="/cart">Return to cart</Link></div></div></main>;
  return <main className="wrap section checkout-page"><div className="checkout-head"><span className="kicker">Secure checkout</span><h1>Complete your order.</h1><div className="checkout-progress">{steps.map((label,index)=><div className={index<=step?"active":""} key={label}><i>{index<step?<Check/>:index+1}</i><span>{label}</span></div>)}</div></div><div className="checkout-layout"><section className="checkout-card">
    {step===0&&<form onSubmit={addressSubmit}><MapPin/><h2>Where should we send it?</h2><div className="form-two"><label className="field-label">Full name<input required minLength={2} className="field" value={customer.name} onChange={e=>update("name",e.target.value)}/></label><label className="field-label">Phone<input required minLength={7} className="field" value={customer.phone} onChange={e=>update("phone",e.target.value)}/></label><label className="field-label full">Address<input required minLength={10} className="field" value={customer.address} onChange={e=>update("address",e.target.value)}/></label><label className="field-label">City<input required minLength={2} className="field" value={customer.city} onChange={e=>update("city",e.target.value)}/></label><label className="field-label">PIN code<input required inputMode="numeric" pattern="[0-9]{6}" className="field" value={customer.postcode} onChange={e=>update("postcode",e.target.value)}/></label><label className="field-label full">Email<input required type="email" className="field" value={customer.email} onChange={e=>update("email",e.target.value)}/></label></div><div className="checkout-nav"><span/><button className="btn btn-primary">Continue<ArrowRight/></button></div></form>}
    {step===1&&<div><PackageCheck/><h2>Choose delivery.</h2><label className="delivery-option"><input type="radio" name="delivery" defaultChecked/><span><strong>Standard delivery</strong><small>Timing confirmed for your address before payment.</small></span><b>Calculated</b></label><label className="delivery-option"><input type="radio" name="delivery"/><span><strong>Need it by a date?</strong><small>Our team will confirm feasibility for custom print.</small></span><b>Request</b></label><div className="checkout-nav"><button className="btn btn-secondary" onClick={()=>setStep(0)}><ArrowLeft/>Back</button><button className="btn btn-primary" onClick={()=>setStep(2)}>Continue<ArrowRight/></button></div></div>}
    {step===2&&<div><CreditCard/><h2>Confirm and create order</h2><div className="integration-note"><strong>Your identity, designs and total are verified by the backend.</strong><p>Development checkout creates a clearly marked test payment intent. Production confirmation requires a trusted payment provider event.</p></div>{error&&<p className="form-error" role="alert">{error}</p>}<div className="checkout-nav"><button className="btn btn-secondary" onClick={()=>setStep(1)}><ArrowLeft/>Back</button><button className="btn btn-primary" disabled={busy} onClick={()=>void createOrder()}>{busy?"Creating order…":"Create secure payment"}<ArrowRight/></button></div></div>}
    {step===3&&<div><Check/><h2>Payment intent created.</h2><p>Your order reference is <strong>{order?.id}</strong>. Its current status is {order?.status?.replaceAll("_", " ")}.</p><div className="integration-note"><strong>Amount due: ₹{Number(order?.total??0).toLocaleString("en-IN")}</strong><p>{order?.payment_intent?.development_only ? "Development-only payment: no live charge was made." : "Payment must be completed with the configured provider."} Untrusted client confirmation cannot confirm an order.</p></div><Link className="btn btn-primary" href="/shop">Continue shopping</Link></div>}
  </section><aside className="checkout-summary"><h3>Your products</h3>{cart?.items.map(item=><div className="checkout-item" key={item.id}><div className="checkout-photo">{item.media[0]&&<ProductImage src={item.media[0].url} alt={item.media[0].alt||item.name} crop={item.media[0].crop} sizes="58px"/>}</div><span><strong>{item.name}</strong><small>{String(item.customization.customization_mode??"Product").replaceAll("_", " ")} · Qty {item.quantity}</small></span><b>₹{(Number(item.unit_price)*item.quantity).toLocaleString("en-IN")}</b></div>)}<div className="checkout-total"><span>Total</span><strong>₹{Number(cart?.total??0).toLocaleString("en-IN")}</strong></div></aside></div></main>;
}
