"use client";

import { useEffect, useState } from "react";

type Dashboard = {
  shop_name: string;
  seller_status: string;
  products: { total: number; draft: number; pending_review: number; published: number; archived: number };
  orders: { total: number; awaiting_action: number; in_production: number };
  print_jobs: { total: number; queued: number; in_progress: number };
  low_stock_variants: number;
  categories: { approved: number; requested: number };
};

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export function DashboardOverview({ initialData }: { initialData?: Dashboard }) {
  const [data, setData] = useState<Dashboard | undefined>(initialData);
  const [error, setError] = useState("");

  useEffect(() => {
    if (initialData) return;
    fetch(`${apiUrl}/seller/dashboard`, { credentials: "include" })
      .then(async response => {
        if (!response.ok) throw new Error(response.status === 403 ? "Your seller account is awaiting approval." : "Sign in to view the seller dashboard.");
        return response.json() as Promise<Dashboard>;
      })
      .then(setData)
      .catch(reason => setError(reason instanceof Error ? reason.message : "Dashboard unavailable."));
  }, [initialData]);

  if (error) return <div className="seller-state" role="alert"><h1>Dashboard unavailable</h1><p>{error}</p></div>;
  if (!data) return <div className="seller-state" aria-live="polite"><h1>Seller dashboard</h1><p>Sign in to manage your shop. Loading live shop metrics…</p></div>;

  const metrics = [
    ["Products", data.products.total],
    ["Published", data.products.published],
    ["Orders", data.orders.total],
    ["Print jobs", data.print_jobs.total],
    ["Low stock", data.low_stock_variants],
    ["Approved categories", data.categories.approved],
  ] as const;
  const empty = metrics.every(([, value]) => value === 0);

  return <>
    <header className="seller-page-head"><div><span className="kicker">Live seller workspace</span><h1>{data.shop_name}</h1><p>Products, orders and production work update from your shop records.</p></div><span className="seller-status">{data.seller_status}</span></header>
    <section className="seller-metrics" aria-label="Shop metrics">{metrics.map(([label, value]) => <article key={label}><small>{label}</small><strong>{value}</strong></article>)}</section>
    {empty ? <section className="seller-empty"><h2>Your shop is ready for its first listing</h2><p>Add a product to start receiving customised print orders.</p></section> : null}
  </>;
}
