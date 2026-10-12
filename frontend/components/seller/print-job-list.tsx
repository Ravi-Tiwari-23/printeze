"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

export type PrintJobSummary = { id: string; order_id: string; status: string; quantity: number; product_name: string; variant?: string | null; created_at?: string };
const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const tabs = ["ALL", "NEW", "READY_FOR_PRODUCTION", "IN_PRODUCTION", "QUALITY_CHECK", "PACKED", "SHIPPED"];

export function PrintJobList({ initialJobs }: { initialJobs?: PrintJobSummary[] }) {
  const [jobs, setJobs] = useState(initialJobs ?? []);
  const [status, setStatus] = useState("ALL");
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    if (initialJobs) return;
    const query = new URLSearchParams();
    if (status !== "ALL") query.set("status", status);
    if (search) query.set("search", search);
    fetch(`${apiUrl}/seller/print-jobs?${query}`, { credentials: "include" })
      .then(async response => {
        if (!response.ok) throw new Error("Sign in with an active seller account to view production work.");
        return response.json() as Promise<{ items: PrintJobSummary[] }>;
      })
      .then(data => { setJobs(data.items); setError(""); })
      .catch(reason => setError(reason instanceof Error ? reason.message : "Print jobs unavailable."));
  }, [initialJobs, search, status]);
  const visible = initialJobs ? jobs.filter(job => (status === "ALL" || job.status === status)
    && (!search || `${job.id} ${job.order_id} ${job.product_name}`.toLowerCase().includes(search.toLowerCase()))) : jobs;
  return <section className="seller-jobs">
    <nav className="job-tabs" aria-label="Print job status">{tabs.map(tab => <button key={tab} type="button" aria-pressed={status === tab} onClick={() => setStatus(tab)}>{tab.replaceAll("_", " ")}</button>)}</nav>
    <label className="job-search">Search order, job or product<input value={search} onChange={event => setSearch(event.target.value)} placeholder="Search production work" /></label>
    {error ? <p className="form-error" role="alert">{error}</p> : null}
    {!error && visible.length === 0 ? <div className="seller-empty"><h2>No print jobs in this view</h2><p>Confirmed customised orders will appear here automatically.</p></div> : null}
    <div className="job-list">{visible.map(job => <article key={job.id}><div><small>Order {job.order_id}</small><h2>{job.product_name}</h2><p>{job.variant ? `${job.variant} · ` : ""}{job.quantity} units</p></div><span className="job-status">{job.status.replaceAll("_", " ")}</span><Link className="btn btn-outline" href={`/seller/print-jobs/${job.id}`}>Open job</Link></article>)}</div>
  </section>;
}
