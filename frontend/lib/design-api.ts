import type { DesignCore } from "@/components/editor/design-state";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${apiUrl}${path}`, { credentials: "include", ...init, headers: { "Content-Type": "application/json", ...init.headers } });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error?.message ?? "Design request failed");
  return data as T;
}

export async function loadDesign(id: string): Promise<DesignCore> {
  const saved = await request<{ document: DesignCore }>(`/designs/${encodeURIComponent(id)}`);
  return saved.document;
}

export function listDesigns(): Promise<Array<{ id: string; name: string; product_id: string; product_slug: string | null; version: number; updated_at: string }>> {
  return request("/designs");
}

export function saveDesign(name: string, document: DesignCore, csrfToken: string, id?: string, expectedVersion?: number) {
  return request(id ? `/designs/${id}` : "/designs", {
    method: id ? "PUT" : "POST",
    headers: { "X-CSRF-Token": csrfToken },
    body: JSON.stringify({ name, document, ...(id ? { expected_version: expectedVersion } : {}) }),
  });
}
