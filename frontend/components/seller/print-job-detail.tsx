"use client";

import { useEffect, useState } from "react";
import type { PrintJobSummary } from "./print-job-list";

type Asset = { id: string; view: string; kind: string; width_px?: number | null; height_px?: number | null; dpi?: number | null; download_url: string };
type JobEvent = { id: string; from_status?: string | null; to_status: string; actor_type: string; note: string; created_at?: string };
export type PrintJobDetailData = PrintJobSummary & { next_statuses: string[]; product: Record<string, unknown>; pricing: Record<string, unknown>; design: Record<string, unknown>; assets: Asset[]; events: JobEvent[] };
const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export function PrintJobDetailLoader({ jobId }: { jobId: string }) {
  const [job, setJob] = useState<PrintJobDetailData>();
  const [error, setError] = useState("");
  useEffect(() => {
    fetch(`${apiUrl}/seller/print-jobs/${encodeURIComponent(jobId)}`, { credentials: "include" })
      .then(async response => {
        if (!response.ok) throw new Error(response.status === 404 ? "Print job not found." : "Sign in with the seller account that owns this job.");
        return response.json() as Promise<PrintJobDetailData>;
      })
      .then(setJob)
      .catch(reason => setError(reason instanceof Error ? reason.message : "Print job unavailable."));
  }, [jobId]);
  if (error) return <div className="seller-state" role="alert"><h1>Unable to open print job</h1><p>{error}</p></div>;
  if (!job) return <div className="seller-state" aria-live="polite"><h1>Loading print job</h1><p>Preparing the protected production specification…</p></div>;
  return <PrintJobDetail initialJob={job} />;
}

export function PrintJobDetail({ initialJob }: { initialJob: PrintJobDetailData }) {
  const [job, setJob] = useState(initialJob);
  const [note, setNote] = useState("");
  const [message, setMessage] = useState("");
  async function mutate(path: string, body: object) {
    const response = await fetch(`${apiUrl}${path}`, { method: "POST", credentials: "include", headers: { "Content-Type": "application/json", "X-CSRF-Token": sessionStorage.getItem("printeze_csrf") ?? "" }, body: JSON.stringify(body) });
    if (!response.ok) throw new Error((await response.json()).error?.message ?? "Action failed.");
    return response.json();
  }
  async function advance(toStatus: string) {
    try { setJob(await mutate(`/seller/print-jobs/${job.id}/transition`, { to_status: toStatus, note })); setMessage("Print job status updated."); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Status update failed."); }
  }
  async function reportProblem() {
    try { await mutate(`/seller/print-jobs/${job.id}/problems`, { note }); setMessage("Problem reported to Printezy.shop support."); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Problem report failed."); }
  }
  return <article className="job-detail">
    <header><div><small>Order {job.order_id}</small><h1>{job.product_name}</h1><p>{job.quantity} units · {job.status.replaceAll("_", " ")}</p></div><button className="btn btn-outline" type="button" onClick={() => window.print()}>Print specification</button></header>
    <section><h2>Production downloads</h2>{job.assets.length ? <div className="job-assets">{job.assets.map(asset => <a className="btn btn-outline" key={asset.id} href={`${apiUrl}${asset.download_url}`}>{asset.view} {asset.kind}{asset.dpi ? ` · ${asset.dpi} DPI` : ""}</a>)}</div> : <p>No production files are available yet.</p>}</section>
    <section className="job-spec"><h2>Specification</h2><dl><div><dt>Product</dt><dd>{job.product_name}</dd></div><div><dt>Quantity</dt><dd>{job.quantity}</dd></div><div><dt>Pricing snapshot</dt><dd><pre>{JSON.stringify(job.pricing, null, 2)}</pre></dd></div><div><dt>Design snapshot</dt><dd><pre>{JSON.stringify(job.design, null, 2)}</pre></dd></div></dl></section>
    <section><h2>Production actions</h2><label>Internal note or problem details<textarea value={note} onChange={event => setNote(event.target.value)} /></label><div className="job-actions">{job.next_statuses.map(status => <button className="btn btn-primary" key={status} type="button" onClick={() => advance(status)}>Mark {status.replaceAll("_", " ")}</button>)}<button className="btn btn-outline" type="button" onClick={reportProblem}>Report a problem</button></div>{message ? <p role="status">{message}</p> : null}</section>
    <section><h2>Job history</h2><ol className="job-history">{job.events.map(event => <li key={event.id}><strong>{event.to_status.replaceAll("_", " ")}</strong><span>{event.actor_type}{event.note ? ` · ${event.note}` : ""}</span></li>)}</ol></section>
  </article>;
}
