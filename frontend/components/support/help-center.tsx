"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { API_BASE_URL } from "@/lib/api-config";

type Article = { question: string; answer: string };
const groups: { title: string; category: string; articles: Article[] }[] = [
  { title: "Orders & Delivery", category: "ORDER", articles: [
    {question:"Where is my order?",answer:"Sign in and open My Orders to see the latest recorded status and order details."},
    {question:"How can I track my order?",answer:"Open My Orders from your account and select the order to review its recorded progress."},
    {question:"My order is delayed.",answer:"Check the status in My Orders. If the expected date has passed, share the order number with support so the team can investigate."},
    {question:"I entered the wrong delivery address.",answer:"Contact support with the order number and the correct address as soon as possible. A change may not be possible after dispatch."},
    {question:"Can I change my delivery address?",answer:"You can update a saved address in your account. For an order already placed, contact support with its number; changes depend on fulfilment progress."},
    {question:"Can I cancel my order?",answer:"Contact support promptly with the order number. Customized work may no longer be cancellable once production begins."},
  ] },
  { title: "Customization & Design", category: "DESIGN", articles: [
    {question:"How do I customize a product?",answer:"Open a product and choose Customize. Available text, image and design options depend on that product's configuration."},
    {question:"Can Printezy create the design for me?",answer:"Products offering Design It For Me let you describe your idea and submit a design request."},
    {question:"What file formats can I upload?",answer:"The editor accepts PNG, JPG and PDF files up to 20 MB where uploads are enabled."},
    {question:"My uploaded design looks blurry.",answer:"Use a higher-resolution source image. The preview may be scaled; ask the team to check artwork before production."},
    {question:"Can I change my design after ordering?",answer:"Contact support promptly with the order number. Changes depend on whether printing has begun."},
  ] },
  { title: "Payments", category: "PAYMENT", articles: [
    {question:"What payment methods are supported?",answer:"Online checkout is unavailable during the limited launch. No live payment should be taken on this site yet."},
    {question:"Payment was deducted but order failed.",answer:"Keep the transaction reference and contact support. The team will investigate before making any refund promise."},
    {question:"Payment is pending.",answer:"Check the payment status with your bank or provider. Do not retry repeatedly if money has already been deducted; contact support with the reference."},
    {question:"I was charged twice.",answer:"Contact support with both transaction references. Do not share full card or banking credentials."},
  ] },
  { title: "Refunds & Replacement", category: "PRODUCT", articles: [
    {question:"How do I request a replacement?",answer:"Contact support with the order number, a description of the issue and photos where useful. The team will review eligibility."},
    {question:"My product arrived damaged.",answer:"Keep the packaging and take clear photos. Contact support with the order number and evidence for review."},
    {question:"I received the wrong product.",answer:"Share the order number and photos with support so the team can compare your order and delivery."},
    {question:"When will my refund arrive?",answer:"Refund timing depends on authorization and the payment provider. Support can check the status of a specific request."},
  ] },
  { title: "Bulk Orders", category: "BULK", articles: [
    {question:"How do I place a bulk order?",answer:"Use the Bulk Orders page to describe the products and quantities you need."},
    {question:"Can I request a quotation?",answer:"Yes. Submit a bulk enquiry with the quantity and requirements so the team can prepare a quote."},
    {question:"Is bulk pricing available?",answer:"Eligible products display quantity tiers. A separate quote may apply for custom requirements."},
    {question:"Can Printezy provide samples?",answer:"Ask the bulk team about your product and quantity. Sample availability and cost depend on the request."},
    {question:"Can institutions place recurring orders?",answer:"Send a bulk enquiry describing your schedule and volumes so the team can discuss an arrangement."},
  ] },
  { title: "Account & Login", category: "OTHER", articles: [
    {question:"I forgot my password.",answer:"Email recovery is unavailable during the limited launch. If you have an existing account, contact support for account help."},
    {question:"I cannot sign in.",answer:"Check your email and password, then try again. If you still cannot sign in, contact support without sharing your password."},
    {question:"How do I change my phone number?",answer:"Sign in and update the mobile number in your account profile. Contact support if you cannot access the account."},
    {question:"How do I update my delivery address?",answer:"Signed-in customers can manage saved addresses from their account dashboard."},
  ] },
  { title: "Product & Printing Quality", category: "PRODUCT", articles: [
    {question:"What printing methods are available?",answer:"Methods depend on the product and design. Ask support for a specific product's production options before ordering."},
    {question:"What material is used?",answer:"Check the product description and available variants. Ask support for specifications not listed there."},
    {question:"How long does printing last?",answer:"Durability varies with the material, print method and care. Ask support about the product you are considering."},
    {question:"What image resolution should I upload?",answer:"Use the highest-resolution original you have. The editor shows print-area requirements where available."},
  ] },
];

type Ticket = {id:string;ticket_number:string;status:string;subject:string;has_attachment:boolean;messages:{id:string;sender:string;body:string}[];access_token?:string};
const labels:Record<string,string>={QUEUED:"Waiting for support",WAITING:"Waiting for customer",RESOLVED:"Resolved"};
const configuredSupportEmail = process.env.NEXT_PUBLIC_SUPPORT_EMAIL?.trim() ?? "";
const alternateSupportEmail = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(configuredSupportEmail) ? configuredSupportEmail : "";

export function HelpCenter() {
  const [query,setQuery]=useState("");
  const [selected,setSelected]=useState<Article|null>(null);
  const [category,setCategory]=useState("OTHER");
  const [resolved,setResolved]=useState(false);
  const [escalating,setEscalating]=useState(false);
  const [ticket,setTicket]=useState<Ticket|null>(null);
  const [token,setToken]=useState("");
  const [error,setError]=useState("");
  const [submissionFailed,setSubmissionFailed]=useState(false);
  const [busy,setBusy]=useState(false);
  const [attachment,setAttachment]=useState<File|null>(null);

  useEffect(()=>{
    const parameters=new URLSearchParams(window.location.search);
    const topic=parameters.get("topic");
    if(topic)setQuery(topic);
    const id=parameters.get("ticket");
    if(!id)return;
    const saved=localStorage.getItem(`printezy-support-${id}`);
    if(!saved)return;
    setToken(saved);
    fetch(`${API_BASE_URL}/support/guest/tickets/${id}`,{headers:{"X-Ticket-Token":saved}})
      .then(async response=>{if(!response.ok)throw new Error();setTicket(await response.json());})
      .catch(()=>setError("We couldn't load this request. Try again later."));
  },[]);

  async function submit(event:FormEvent<HTMLFormElement>){
    event.preventDefault();setBusy(true);setError("");setSubmissionFailed(false);
    const form=event.currentTarget;
    const values=Object.fromEntries(new FormData(form));
    try{
      const response=await fetch(`${API_BASE_URL}/support/guest/tickets`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...values,category})});
      if(!response.ok)throw new Error("Your request couldn't be sent. Please try again.");
      const created:Ticket=await response.json();
      const access=created.access_token??"";
      if(attachment){const files=new FormData();files.append("file",attachment);const upload=await fetch(`${API_BASE_URL}/support/guest/tickets/${created.id}/attachment`,{method:"POST",headers:{"X-Ticket-Token":access},body:files});if(!upload.ok)setError("Your request was saved, but the attachment could not be uploaded.");else created.has_attachment=true;}
      localStorage.setItem(`printezy-support-${created.id}`,access);
      window.history.replaceState(null,"",`/help?ticket=${encodeURIComponent(created.id)}`);
      setToken(access);setTicket(created);form.reset();
    }catch(reason){setSubmissionFailed(true);setError((reason as Error).message);}finally{setBusy(false);}
  }

  async function reply(event:FormEvent<HTMLFormElement>){
    event.preventDefault();if(!ticket)return;setBusy(true);setError("");
    const form=event.currentTarget;
    const body=new FormData(form).get("body")?.toString().trim();
    try{const response=await fetch(`${API_BASE_URL}/support/guest/tickets/${ticket.id}/messages`,{method:"POST",headers:{"Content-Type":"application/json","X-Ticket-Token":token},body:JSON.stringify({body})});if(!response.ok)throw new Error();setTicket(await response.json());form.reset();}
    catch{setError("Your reply couldn't be sent. Please try again.");}finally{setBusy(false);}
  }

  async function downloadAttachment(){
    if(!ticket)return;
    try{const response=await fetch(`${API_BASE_URL}/support/guest/tickets/${ticket.id}/attachment`,{headers:{"X-Ticket-Token":token}});if(!response.ok)throw new Error();const url=URL.createObjectURL(await response.blob());const link=document.createElement("a");link.href=url;link.download="support-attachment";link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
    catch{setError("The attachment couldn't be downloaded. Try again later.");}
  }

  const matches=groups.map(group=>({...group,articles:group.articles.filter(item=>`${item.question} ${item.answer} ${group.title}`.toLowerCase().includes(query.toLowerCase().trim()))})).filter(group=>group.articles.length);
  return <main className="wrap section help-center"><header className="section-heading"><div><span className="kicker">Printezy.shop support</span><h1>Help & Support</h1><p>How can we help you today?</p></div></header>
    {ticket?<section className="account-panel"><h2>{ticket.ticket_number}</h2><p>{ticket.subject} · {labels[ticket.status]??"Open"}</p><p>Save this page in this browser to return to your request.</p>{ticket.has_attachment&&<button className="btn btn-secondary" onClick={()=>void downloadAttachment()}>Download attachment</button>}<div className="support-messages" role="log">{ticket.messages.map(message=><article key={message.id}><strong>{message.sender==="CUSTOMER"?"You":"Support"}</strong><p>{message.body}</p></article>)}</div>{ticket.status!=="RESOLVED"&&<form className="auth-form" onSubmit={reply}><label>Reply<textarea className="field" name="body" minLength={1} maxLength={4000} required/></label><button className="btn btn-primary" disabled={busy}>Send reply</button></form>}</section>:<>
      <label className="field-label help-search">Search for help<input className="field" type="search" value={query} onChange={event=>setQuery(event.target.value)} placeholder="Search for help"/></label>
      <div className="help-category-grid">{matches.map(group=><section className="account-panel" key={group.title}><h2>{group.title}</h2>{group.articles.map(article=><details key={article.question} onToggle={event=>{if(event.currentTarget.open){setSelected(article);setCategory(group.category);setResolved(false);setEscalating(false);}}}><summary>{article.question}</summary><p>{article.answer}</p>{selected===article&&<div className="help-feedback"><p>Did this solve your problem?</p><button type="button" className="btn btn-secondary" onClick={()=>setResolved(true)}>Yes</button><button type="button" className="btn btn-secondary" onClick={()=>{setEscalating(true);setResolved(false);}}>No, I need more help</button>{resolved&&<p role="status">Glad we could help.</p>}</div>}</details>)}</section>)}</div>
      {!matches.length&&<div className="empty-state">No help articles found. Try another search.</div>}
      {!escalating?<div className="route-actions"><button className="btn btn-primary" onClick={()=>setEscalating(true)}>Contact support</button><Link className="btn btn-secondary" href="/account/orders">My orders</Link></div>:<section className="account-panel help-escalation"><h2>Need more help?</h2><p>Tell us what happened. You can follow this request from this browser after submitting it.</p><form className="auth-form" onSubmit={submit}><label>Order number (optional)<input className="field" name="order_number" maxLength={80}/></label><label>Problem<select className="field" value={category} onChange={event=>setCategory(event.target.value)}>{[["ORDER","Order"],["DELIVERY","Delivery"],["PRODUCT","Product"],["PAYMENT","Payment"],["DESIGN","Design"],["BULK","Bulk order"],["OTHER","Other"]].map(([value,label])=><option value={value} key={value}>{label}</option>)}</select></label><label>Subject<input className="field" name="subject" required minLength={3} maxLength={160} defaultValue={selected?.question??""}/></label><label>Describe the problem<textarea className="field" name="body" required minLength={10} maxLength={4000}/></label><label>Email<input className="field" type="email" name="email" required/></label><label>Mobile (optional)<input className="field" name="mobile" inputMode="tel" maxLength={40}/></label><label>Attachment (optional)<input type="file" accept="image/png,image/jpeg,application/pdf" onChange={event=>setAttachment(event.target.files?.[0]??null)}/></label><button className="btn btn-primary" disabled={busy}>Contact support</button></form></section>}
    </>}{error&&<div className="account-message" role="alert"><p>{error}</p>{submissionFailed&&<><p>Your details remain in this form. No ticket was created.</p>{alternateSupportEmail?<a href={`mailto:${alternateSupportEmail}`}>Email support instead</a>:<p>No verified alternative contact is configured yet. Please retry when support is available.</p>}</>}</div>}
  </main>;
}
