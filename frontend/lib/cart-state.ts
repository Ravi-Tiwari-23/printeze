export type CartUpdateSource = {
  product_id: string;
  variant_id: string | null;
  saved_design_id?: string | null;
  customization: Record<string, unknown>;
};

export function cartUpdatePayload(item: CartUpdateSource, quantity: number) {
  return {
    product_id: item.product_id,
    variant_id: item.variant_id,
    saved_design_id: item.saved_design_id ?? null,
    customization: item.customization,
    quantity,
  };
}
