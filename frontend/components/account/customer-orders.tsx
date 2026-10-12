"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

export type CustomerOrder = { id: string; status: string; payment_status: string; total: string; created_at?: string; items: { id: string; product_name: string; quantity: number; saved_design_id?: string | null }[]; fulfilment: { id: string; status: string; product_name: string; quantity: number }[]; delivery?: Record<string, string>; timeline?: { id: string; status: string; created_at?: string }[] };
const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export function CustomerOrders({ initialOrders }: { initialOrders?: CustomerOrder[] }) {
  const [orders, setOrders] = useState(initialOrders ?? []);
  const [error, setError] = useState("");
  useEffect(() => {
    if (initialOrders) return;
    fetch(`${apiUrl}/account/orders`, { credentials: "include" })
      .then(async response => response.ok ? response.json() : Promise.reject(new Error("Sign in to view your orders.")))
      .then(data => setOrders(data.items)).catch(reason => setError(reason.message));
  }, [initialOrders]);
  if (error) return <div className="seller-state" role="alert"><h1>Orders unavailable</h1><p>{error}</p></div>;
  return <section className="customer-orders"><header><span className="kicker">Customer account</span><h1>Your orders</h1><p>Track each personalised item from confirmation through delivery.</p></header>{orders.length === 0 ? <div className="seller-empty"><h2>No orders yet</h2><p>Your confirmed Printezy.shop orders will appear here.</p></div> : orders.map(order => <article key={order.id}><div><small>Order {order.id}</small><h2>{order.items.map(item => item.product_name).join(", ")}</h2><p>{order.items.reduce((total, item) => total + item.quantity, 0)} items · ₹{Number(order.total).toLocaleString("en-IN")}</p></div><span className="status-text">{(order.fulfilment[0]?.status ?? order.status).replaceAll("_", " ")}</span><Link className="btn btn-outline" href={`/account/orders/${order.id}`}>Track order</Link></article>)}</section>;
}

export function CustomerOrderDetail({ orderId }: { orderId: string }) {
  const [order, setOrder] = useState<CustomerOrder>();
  const [error, setError] = useState("");
  useEffect(() => {
    fetch(`${apiUrl}/account/orders/${encodeURIComponent(orderId)}`, { credentials: "include" })
      .then(async response => response.ok ? response.json() : Promise.reject(new Error(response.status === 404 ? "Order not found." : "Sign in to track this order.")))
      .then(setOrder).catch(reason => setError(reason.message));
  }, [orderId]);
  if (error) return <div className="seller-state" role="alert"><h1>Order unavailable</h1><p>{error}</p></div>;
  if (!order) return <div className="seller-state" aria-live="polite"><h1>Loading order</h1><p>Preparing your fulfilment timeline…</p></div>;
  return <article className="customer-order-detail"><header><span className="kicker">Order {order.id}</span><h1>Order tracking</h1><p>Payment {order.payment_status.replaceAll("_", " ")} · ₹{Number(order.total).toLocaleString("en-IN")}</p></header><section><h2>Items</h2>{order.items.map(item => <div key={item.id}><strong>{item.product_name}</strong><span>Quantity {item.quantity}</span>{item.saved_design_id ? <Link href="/account/customer/dashboard">View saved design</Link> : null}</div>)}</section><section><h2>Fulfilment timeline</h2><ol>{order.timeline?.map(event => <li key={event.id}><strong>{event.status.replaceAll("_", " ")}</strong>{event.created_at ? <time>{new Date(event.created_at).toLocaleString("en-IN")}</time> : null}</li>)}</ol></section><section><h2>Delivery</h2><p>{order.delivery?.name}<br />{order.delivery?.address}<br />{order.delivery?.city} {order.delivery?.postcode}</p></section></article>;
}
