"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { sellerRequest, type SellerOrder } from "@/lib/seller-api";

export function SellerOrders({initialOrders}:{initialOrders?:SellerOrder[]}) {
  const [orders,setOrders]=useState<SellerOrder[]|null>(initialOrders??null);
  const [error,setError]=useState("");
  useEffect(()=>{if(initialOrders)return; void sellerRequest<{items:SellerOrder[]}>("/orders").then(data=>setOrders(data.items)).catch(reason=>setError((reason as Error).message));},[initialOrders]);
  if(error)return <div className="seller-state" role="alert">{error}</div>;
  if(!orders)return <p role="status">Loading assigned orders…</p>;
  if(!orders.length)return <div className="seller-empty"><h2>No assigned orders yet</h2><p>Paid marketplace orders for your products will appear here.</p></div>;
  return <div className="seller-order-list">{orders.map(order=><article key={`${order.id}-${order.product_name}`}><div><small>{new Date(order.created_at).toLocaleDateString("en-IN")}</small><h2>{order.product_name}</h2><p>{order.shipping_city} {order.shipping_postcode} · Quantity {order.quantity}</p></div><div><strong>₹{Number(order.line_total).toLocaleString("en-IN")}</strong><span>{order.print_job_status??order.status}</span>{order.print_job_id&&<Link href={`/seller/print-jobs/${order.print_job_id}`}>Open print job</Link>}</div></article>)}</div>;
}
