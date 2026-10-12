export const WISHLIST_STORAGE_KEY = "printeze-favourites";
export const WISHLIST_UPDATED_EVENT = "printeze-wishlist-updated";
export const CART_UPDATED_EVENT = "printeze-cart-updated";

export function readAnonymousWishlist(storage: Pick<Storage, "getItem">): string[] {
  try {
    const value: unknown = JSON.parse(storage.getItem(WISHLIST_STORAGE_KEY) ?? "[]");
    if (!Array.isArray(value)) return [];
    return [...new Set(value.filter((item): item is string => typeof item === "string" && item.length > 0))];
  } catch {
    return [];
  }
}

export function cartItemCount(cart: { items?: Array<{ quantity: number }> }): number {
  return (cart.items ?? []).reduce((total, item) => total + (Number.isFinite(item.quantity) && item.quantity > 0 ? item.quantity : 0), 0);
}

export function filterWishlistProducts<T extends { id: string }>(products: T[], ids: string[]): T[] {
  const byId = new Map(products.map((product) => [product.id, product]));
  return ids.flatMap((id) => byId.get(id) ?? []);
}
