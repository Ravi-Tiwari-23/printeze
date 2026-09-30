"use client";

import { FormEvent, useState } from "react";
import { ArrowLeft, ArrowRight, Check, Paperclip, X } from "lucide-react";
import type { Product } from "@/lib/types";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const styles = ["Minimal", "Modern", "Corporate", "Premium", "Fun", "Bold", "Elegant", "Sporty", "College / Youth", "Professional", "Festive", "Not sure"];

export function DesignRequestPanel({ product, quantity, giftDetails, onClose, onCreated }: { product: Product; quantity: number; giftDetails: Record<string, unknown>; onClose: () => void; onCreated: (reference: string) => void }) {
  const [step, setStep] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [referenceFile, setReferenceFile] = useState<File | null>(null);
  const [form, setForm] = useState({ customer_name: "", customer_email: "", includes: ["Name/Text"], idea_description: "", requested_text: "", style_preference: "Modern", preferred_colors: "", instructions: "", deadline: "" });
  const update = (key: string, value: string | string[]) => setForm(valueBefore => ({...valueBefore, [key]: value}));
  function toggleInclude(value: string) { update("includes", form.includes.includes(value) ? form.includes.filter(item => item !== value) : [...form.includes, value]); }
  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const response = await fetch(`${apiUrl}/design-requests/`, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({
        product_slug: product.slug, customer_name: form.customer_name, customer_email: form.customer_email,
        idea_description: form.idea_description, requested_text: form.requested_text || null,
        style_preference: form.style_preference, preferred_colors: form.preferred_colors.split(",").map(value => value.trim()).filter(Boolean),
        details: { includes: form.includes, additional_instructions: form.instructions, gift: giftDetails }, quantity,
        deadline: form.deadline || null,
      })});
      const result = await response.json();
      if (!response.ok) throw new Error(result.error?.message ?? "We couldn’t send your design request.");
      if (referenceFile) {
        const upload = new FormData(); upload.set("file", referenceFile);
        const uploadResponse = await fetch(`${apiUrl}/design-requests/${result.reference}/attachments`, {method:"POST", body:upload});
        if (!uploadResponse.ok) throw new Error("Your request was saved, but the reference file could not be uploaded.");
      }
      onCreated(result.reference); setStep(5);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Something went wrong."); }
    finally { setBusy(false); }
  }
  return <div className="modal-backdrop" role="presentation"><section className="design-dialog" role="dialog" aria-modal="true" aria-labelledby="design-dialog-title"><button className="dialog-close" onClick={onClose} aria-label="Close design request"><X/></button><div className="dialog-head"><span className="kicker">Design it for me</span><h2 id="design-dialog-title">Tell us your idea. We’ll help create it.</h2><div className="step-progress" aria-label={`Step ${step} of 5`}>{[1,2,3,4,5].map(value => <i className={value <= step ? "active" : ""} key={value}/>)}</div></div>
    {step === 1 && <div className="dialog-step"><small>Step 1 · What are you designing?</small><div className="request-product"><strong>{product.name}</strong><span>Quantity: {quantity}</span></div><p>What should the design include?</p><div className="choice-grid">{["Name/Text","Logo","Photo","Illustration","Event details","Institution branding","Company branding","Something else"].map(value => <button className={form.includes.includes(value) ? "active" : ""} onClick={() => toggleInclude(value)} key={value}>{form.includes.includes(value) && <Check size={14}/>} {value}</button>)}</div></div>}
    {step === 2 && <div className="dialog-step"><small>Step 2 · Describe your idea</small><label className="field-label">What are you imagining?<textarea className="field textarea" minLength={10} value={form.idea_description} onChange={event => update("idea_description", event.target.value)} placeholder="Black T-shirt for our college coding club. Put our logo on the left chest…"/></label><label className="field-label">Exact text, if any<input className="field" value={form.requested_text} onChange={event => update("requested_text", event.target.value)}/></label><label className="upload-drop"><Paperclip/><span><strong>{referenceFile ? referenceFile.name : "Add a reference file"}</strong><small>Optional PNG, JPG or PDF · up to 20 MB</small></span><input type="file" accept="image/png,image/jpeg,application/pdf" onChange={event => setReferenceFile(event.target.files?.[0] ?? null)}/></label></div>}
    {step === 3 && <div className="dialog-step"><small>Step 3 · Set the direction</small><label className="field-label">Style preference<select className="field" value={form.style_preference} onChange={event => update("style_preference", event.target.value)}>{styles.map(value => <option key={value}>{value}</option>)}</select></label><label className="field-label">Preferred colors<input className="field" value={form.preferred_colors} onChange={event => update("preferred_colors", event.target.value)} placeholder="Black, red, use logo colors…"/></label><label className="field-label">Additional instructions<textarea className="field textarea short" value={form.instructions} onChange={event => update("instructions", event.target.value)}/></label></div>}
    {step === 4 && <form className="dialog-step" onSubmit={submit}><small>Step 4 · Review and send</small><div className="review-card"><b>{product.name} · {quantity} piece{quantity === 1 ? "" : "s"}</b><p>{form.idea_description}</p><span>{form.style_preference} · {form.preferred_colors || "Designer can choose colors"}</span></div><div className="form-two"><label className="field-label">Your name<input required minLength={2} className="field" value={form.customer_name} onChange={event => update("customer_name", event.target.value)}/></label><label className="field-label">Email<input required type="email" className="field" value={form.customer_email} onChange={event => update("customer_email", event.target.value)}/></label></div><label className="field-label">Needed by (optional)<input type="date" className="field" value={form.deadline} onChange={event => update("deadline", event.target.value)}/></label>{error && <p className="form-error" role="alert">{error}</p>}<button className="btn btn-primary" disabled={busy}>{busy ? "Sending…" : "Send design request"}<ArrowRight size={16}/></button></form>}
    {step === 5 && <div className="dialog-step success-step"><span><Check/></span><h3>Your idea is with our design team.</h3><p>The reference has been saved with the item. Production will wait for your proof approval.</p><button className="btn btn-primary" onClick={onClose}>Continue customising</button></div>}
    {step < 4 && <div className="dialog-nav"><button className="btn btn-secondary" disabled={step === 1} onClick={() => setStep(value => Math.max(1,value-1))}><ArrowLeft size={15}/> Back</button><button className="btn btn-primary" disabled={step === 2 && form.idea_description.trim().length < 10} onClick={() => setStep(value => Math.min(4,value+1))}>Continue <ArrowRight size={15}/></button></div>}
  </section></div>;
}
