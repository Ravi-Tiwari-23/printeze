import { ApiError, authRequest } from "@/lib/auth-api";
import { readAnonymousWishlist, WISHLIST_STORAGE_KEY, WISHLIST_UPDATED_EVENT } from "@/lib/storefront-state";
import type { Product } from "@/lib/types";

export type WishlistSnapshot = { ids: string[]; products: Product[]; authenticated: boolean };
type WishlistResponse = { items: Array<{ product: Product }>; count: number };
let pendingSnapshot: Promise<WishlistSnapshot> | null = null;

function announce() { window.dispatchEvent(new Event(WISHLIST_UPDATED_EVENT)); }
function saveGuest(ids: string[]) { localStorage.setItem(WISHLIST_STORAGE_KEY, JSON.stringify(ids)); announce(); }

async function loadWishlistSnapshot(): Promise<WishlistSnapshot> {
  try {
    const response = await authRequest<WishlistResponse>("/account/wishlist");
    return { ids: response.items.map((item) => item.product.id), products: response.items.map((item) => item.product), authenticated: true };
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
    return { ids: readAnonymousWishlist(localStorage), products: [], authenticated: false };
  }
}

export function getWishlistSnapshot(): Promise<WishlistSnapshot> {
  if (!pendingSnapshot) {
    pendingSnapshot = loadWishlistSnapshot();
    const current = pendingSnapshot;
    const release = () => { setTimeout(() => { if (pendingSnapshot === current) pendingSnapshot = null; }, 0); };
    void current.then(release, release);
  }
  return pendingSnapshot;
}

export async function toggleWishlist(productId: string, currentlySaved: boolean): Promise<boolean> {
  try {
    await authRequest(`/account/wishlist/items/${productId}`, { method: currentlySaved ? "DELETE" : "POST" });
    announce();
    return !currentlySaved;
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
    const ids = readAnonymousWishlist(localStorage);
    saveGuest(currentlySaved ? ids.filter((id) => id !== productId) : [...new Set([...ids, productId])]);
    return !currentlySaved;
  }
}

export async function syncGuestWishlist(): Promise<void> {
  const ids = readAnonymousWishlist(localStorage);
  if (!ids.length) return;
  await authRequest("/account/wishlist/merge", { method: "POST", body: JSON.stringify({ product_ids: ids }) });
  localStorage.removeItem(WISHLIST_STORAGE_KEY);
  announce();
}
