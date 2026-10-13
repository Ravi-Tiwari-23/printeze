"use client";
import { useEffect, useState } from "react";
import { listDesigns } from "@/lib/design-api";
import { SavedDesigns } from "@/components/account/saved-designs";

export function AccountDesigns() {
  const [designs, setDesigns] = useState<Awaited<ReturnType<typeof listDesigns>> | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { listDesigns().then(setDesigns).catch((reason) => setError((reason as Error).message)); }, []);
  if (error) return <div className="empty-state" role="alert">{error}</div>;
  if (!designs) return <p role="status">Loading saved designs…</p>;
  return <SavedDesigns designs={designs.filter((item) => item.product_slug).map((item) => ({ id:item.id, name:item.name, version:item.version, product_slug:item.product_slug! }))}/>;
}
