"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

export type NotificationItem = { id: string; kind: string; title: string; body: string; data: { url?: string }; read: boolean; created_at?: string };
const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export function NotificationCenter({ initialItems }: { initialItems?: NotificationItem[] }) {
  const [items, setItems] = useState(initialItems ?? []);
  const [error, setError] = useState("");
  useEffect(() => {
    if (initialItems) return;
    fetch(`${apiUrl}/notifications`, { credentials: "include" })
      .then(async response => response.ok ? response.json() : Promise.reject(new Error("Notifications unavailable")))
      .then(data => setItems(data.items))
      .catch(reason => setError(reason instanceof Error ? reason.message : "Notifications unavailable"));
  }, [initialItems]);
  async function markRead(item: NotificationItem) {
    if (item.read) return;
    const response = await fetch(`${apiUrl}/notifications/${item.id}/read`, { method: "POST", credentials: "include", headers: { "X-CSRF-Token": sessionStorage.getItem("printeze-csrf") ?? "" } });
    if (response.ok) setItems(current => current.map(value => value.id === item.id ? { ...value, read: true } : value));
  }
  const unread = items.filter(item => !item.read).length;
  return <details className="notification-center"><summary>Notifications {unread ? <span>{unread}</span> : null}</summary><div>{error ? <p>{error}</p> : null}{items.length === 0 && !error ? <p>No notifications yet.</p> : items.map(item => <article key={item.id} className={item.read ? "read" : "unread"} onClick={() => markRead(item)}><strong>{item.title}</strong><p>{item.body}</p>{item.data.url ? <Link href={item.data.url}>View details</Link> : null}</article>)}</div></details>;
}
