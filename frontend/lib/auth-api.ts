import { API_BASE_URL, friendlyApiError } from "@/lib/api-config";
const api = API_BASE_URL;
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

export function customerAuthPayload(form: FormData, register: boolean) {
  const values = Object.fromEntries(form);
  // Literal[True] on the existing API requires a JSON boolean, not FormData text.
  return register ? { ...values, accept_terms: form.get("accept_terms") === "true" } : values;
}

export async function authRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  let csrf = typeof window === "undefined" ? "" : sessionStorage.getItem(csrfKey) ?? "";
  const mutation = !["GET","HEAD"].includes((init.method ?? "GET").toUpperCase());
  if (!csrf && mutation && typeof window !== "undefined") {
    try {
      const bootstrap = await fetch(`${api}/auth/session/csrf`, {credentials:"include",headers:{"X-CSRF-Bootstrap":"1"}});
      if (bootstrap.ok) { const data=await bootstrap.json(); csrf=data.csrf_token; sessionStorage.setItem(csrfKey,csrf); }
    } catch { throw new ApiError("We couldn't connect right now. Please try again.", 0); }
  }
  const isFormData = typeof FormData !== "undefined" && init.body instanceof FormData;
  let response: Response;
  try {
    response = await fetch(`${api}${path}`, {
      ...init,
      credentials: "include",
      headers: {
        ...(init.body && !isFormData ? { "Content-Type": "application/json" } : {}),
        ...(csrf ? { "X-CSRF-Token": csrf } : {}),
        ...init.headers,
      },
    });
  } catch {
    throw new ApiError("We couldn't connect right now. Please try again.", 0);
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new ApiError(body.error?.message ?? friendlyApiError(response.status), response.status);
  }
  if (response.status === 204) return undefined as T;
  const body = await response.json();
  if (body.csrf_token && typeof window !== "undefined") sessionStorage.setItem(csrfKey, body.csrf_token);
  return body as T;
}

export function clearCsrf() {
  if (typeof window !== "undefined") sessionStorage.removeItem(csrfKey);
}
