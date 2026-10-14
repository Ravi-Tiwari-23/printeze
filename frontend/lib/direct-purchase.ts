import type { Product } from "./types";

export function directCartPayload(product: Product, variantId: string, quantity: number) {
  if (product.is_demo) throw new Error("Demo previews cannot be purchased.");
  const minimum = product.minimum_quantity ?? 1;
  if (!Number.isInteger(quantity) || quantity < minimum) throw new Error(`This product has a minimum order of ${minimum}.`);
  if (quantity === 1 && product.allow_single_order === false) throw new Error("This product is only available for bulk orders.");
  if (quantity > 9 && !product.bulk_available) throw new Error("Bulk ordering is unavailable for this product.");
  if (product.bulk_available && quantity >= product.quote_threshold) throw new Error("Request a bulk quote for this quantity.");
  const activeVariants = product.variants?.filter(variant => variant.active) ?? [];
  const variant = activeVariants.find(item => item.id === variantId);
  if (activeVariants.length && !variant) throw new Error("Select an available product variant.");
  if (product.track_inventory && (!variant || variant.stock_quantity < quantity)) throw new Error("Not enough inventory is available for this variant.");
  return { product_id: product.id, variant_id: variant?.id ?? null, quantity, customization: {} };
}
