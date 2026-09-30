import type { CustomizationMode, Product } from "@/lib/types";

export type GiftDetails = {
  enabled: boolean;
  message?: string;
  packaging?: string;
  hidePrice?: boolean;
  sendToRecipient?: boolean;
  recipientName?: string;
  recipientAddress?: string;
  recipientPhone?: string;
  deliveryDate?: string;
};

export type CartEntry = {
  id: string;
  product_id: string;
  slug: string;
  name: string;
  unit_price: number;
  quantity: number;
  customization_mode: CustomizationMode;
  text: string;
  font: string;
  text_color: string;
  alignment: string;
  placement: string;
  artwork_file_key?: string;
  artwork_preview?: string;
  design_request_reference?: string;
  options: Record<string, string>;
  preview_kind: Product["preview_kind"];
  purchase_type: "personal" | "gift" | "bulk";
  gift: GiftDetails;
};

export function readCart(): CartEntry[] {
  if (typeof window === "undefined") return [];
  try { return JSON.parse(localStorage.getItem("printeze-cart") ?? "[]"); } catch { return []; }
}

export function writeCart(items: CartEntry[]) {
  localStorage.setItem("printeze-cart", JSON.stringify(items));
  window.dispatchEvent(new Event("printeze-cart-updated"));
}
