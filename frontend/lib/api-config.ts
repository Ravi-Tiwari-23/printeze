/** Browser calls stay on the storefront origin; the server uses the configured API. */
export const API_UPSTREAM_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1").replace(/\/$/, "");
export const API_BASE_URL = typeof window === "undefined" ? API_UPSTREAM_URL : "/api/v1";

export function friendlyApiError(status: number): string {
  if (status === 401) return "Please sign in to continue.";
  if (status === 403) return "You don't have access to this request.";
  if (status === 404) return "The requested item could not be found.";
  return "We couldn't load this right now.";
}
