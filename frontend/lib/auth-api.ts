const api = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const csrfKey = "printeze-csrf";

export type AuthUser = {
  id: string;
  email: string;
  role: string;
  email_verified: boolean;
  full_name: string;
  mobile: string | null;
};

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

export async function authRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const csrf = typeof window === "undefined" ? "" : sessionStorage.getItem(csrfKey) ?? "";
  const isFormData = typeof FormData !== "undefined" && init.body instanceof FormData;
  const response = await fetch(`${api}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      ...(init.body && !isFormData ? { "Content-Type": "application/json" } : {}),
      ...(csrf ? { "X-CSRF-Token": csrf } : {}),
      ...init.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new ApiError(body.error?.message ?? "Request failed", response.status);
  }
  if (response.status === 204) return undefined as T;
  const body = await response.json();
  if (body.csrf_token && typeof window !== "undefined") sessionStorage.setItem(csrfKey, body.csrf_token);
  return body as T;
}

export function clearCsrf() {
  if (typeof window !== "undefined") sessionStorage.removeItem(csrfKey);
}
