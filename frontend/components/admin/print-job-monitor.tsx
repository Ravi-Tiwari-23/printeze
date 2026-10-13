"use client";

import { useEffect, useState } from "react";
import {authRequest} from "@/lib/auth-api";

type Job = { id: string; order_id: string; seller_id?: string | null; seller_name: string; product_name: string; category_name?: string | null; status: string; quantity: number };
type JobDetail = Job & { customer?: Record<string, string>; assets: { id: string; view: string; kind: string; download_url: string }[]; events: { id: string; to_status: string; note: string }[] };
const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export function PrintJobMonitor({ adminKey, initialJobs }: { adminKey: string; initialJobs?: Job[] }) {
  const [jobs, setJobs] = useState(initialJobs ?? []);
  const [selected, setSelected] = useState<JobDetail>();
  const [status, setStatus] = useState("");
  const [seller, setSeller] = useState("");
  const [order, setOrder] = useState("");
  const [note, setNote] = useState("");
  const [message, setMessage] = useState("");
  async function request(path: string, init?: RequestInit) {
    if(!adminKey)return authRequest(`/admin/print-jobs${path}`,init);
    const response = await fetch(`${apiUrl}/admin/print-jobs${path}`, { ...init, headers: { "Content-Type": "application/json", "X-Admin-Key": adminKey, ...init?.headers } });
    if (!response.ok) throw new Error((await response.json()).error?.message ?? "Admin request failed.");
    return response.json();
  }
  useEffect(() => {
    if (initialJobs) return;
    const query = new URLSearchParams();
    if (status) query.set("status", status);
    if (seller) query.set("seller_id", seller);
    if (order) query.set("order_id", order);
    request(`?${query}`).then(data => setJobs(data.items)).catch(error => setMessage(error.message));
    // Requests are keyed only by the visible admin filters.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialJobs, order, seller, status]);
  async function open(job: Job) {
    try { setSelected(await request(`/${job.id}`)); setMessage(""); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Could not open job."); }
  }
  async function escalate() {
    if (!selected) return;
    try { await request(`/${selected.id}/escalations`, { method: "POST", body: JSON.stringify({ severity: "HIGH", note }) }); setMessage("Escalation sent to the seller and recorded in the audit log."); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Escalation failed."); }
  }
  async function downloadAsset(asset: JobDetail["assets"][number]) {
    const response = await fetch(new URL(asset.download_url, new URL(apiUrl).origin).toString(), { credentials:"include", headers: { "X-Admin-Key": adminKey } });
    if (!response.ok) { setMessage("Production asset download failed."); return; }
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a"); link.href = url; link.download = `${asset.view}-${asset.kind.toLowerCase()}`; link.click(); URL.revokeObjectURL(url);
  }
  return <section className="admin-job-monitor">
    <div className="admin-filters"><input className="field" aria-label="Order reference" placeholder="Order reference" value={order} onChange={event => setOrder(event.target.value)} /><input className="field" aria-label="Seller ID" placeholder="Seller ID" value={seller} onChange={event => setSeller(event.target.value)} /><select className="field" aria-label="Print job status" value={status} onChange={event => setStatus(event.target.value)}><option value="">All statuses</option>{["NEW", "DESIGN_REVIEW", "READY_FOR_PRODUCTION", "IN_PRODUCTION", "QUALITY_CHECK", "PACKED", "SHIPPED", "DELIVERED", "COMPLETED", "CANCELLED"].map(value => <option key={value}>{value}</option>)}</select></div>
    {message ? <p role="status" className="form-success">{message}</p> : null}
    <div className="admin-table-scroll" tabIndex={0} aria-label="Scrollable print jobs table"><table className="admin-table"><caption className="sr-only">Marketplace print jobs with seller ownership and production status</caption><thead><tr><th>Order / Job</th><th>Seller</th><th>Product / Category</th><th>Quantity</th><th>Status</th><th>Action</th></tr></thead><tbody>{jobs.map(job => <tr key={job.id}><td>{job.order_id}<small>{job.id}</small></td><td>{job.seller_name}<small>{job.seller_id}</small></td><td>{job.product_name}<small>{job.category_name}</small></td><td>{job.quantity}</td><td><span className="status-text">{job.status.replaceAll("_", " ")}</span></td><td><button type="button" onClick={() => open(job)}>Inspect</button></td></tr>)}</tbody></table></div>
    {selected ? <aside className="admin-job-detail"><h2>{selected.product_name}</h2><p>Order {selected.order_id} · {selected.seller_name}</p><h3>Protected customer detail</h3><dl>{Object.entries(selected.customer ?? {}).map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}</dl><h3>Production assets</h3>{selected.assets.map(asset => <button key={asset.id} className="btn btn-outline" type="button" onClick={() => downloadAsset(asset)}>{asset.view} {asset.kind}</button>)}<h3>Escalate</h3><label>Escalation note<textarea className="field textarea" value={note} onChange={event => setNote(event.target.value)} /></label><button className="btn btn-primary" type="button" onClick={escalate}>Send high-priority escalation</button></aside> : null}
  </section>;
}
