import { authRequest } from "@/lib/auth-api";
import type { Product } from "@/lib/types";

export type SellerCategory = { id:string; slug:string; name:string };
export type SellerOrder = { id:string; status:string; created_at:string; product_name:string; quantity:number; line_total:number; print_job_id:string|null; print_job_status:string|null; shipping_city:string; shipping_postcode:string };

export function sellerRequest<T>(path:string, init:RequestInit={}) { return authRequest<T>(`/seller${path}`, init); }
export async function approvedSellerCategories(): Promise<SellerCategory[]> {
  const data = await sellerRequest<{available:Array<{id:string;slug:string;name:string;children:Array<{id:string;slug:string;name:string}>}>;selected:Array<{slug:string;name:string;status:string}>}>("/categories");
  const approved = new Set(data.selected.filter((item)=>item.status==="APPROVED").map((item)=>item.slug));
  const flat = data.available.flatMap((parent)=>[{id:parent.id,slug:parent.slug,name:parent.name},...parent.children]);
  return flat.filter((item)=>approved.has(item.slug));
}
export function sellerProducts() { return sellerRequest<{items:Product[];total:number}>("/products"); }
