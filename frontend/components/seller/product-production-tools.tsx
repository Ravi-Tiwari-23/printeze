"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { sellerRequest } from "@/lib/seller-api";
import type { Variant } from "@/lib/types";

type Template={id:string;category_id:string;name:string;areas:Array<{view:string;code:string}>};

export function ProductProductionTools({productId}:{productId:string}){
  const [variants,setVariants]=useState<Variant[]>([]),[templates,setTemplates]=useState<Template[]>([]),[message,setMessage]=useState("");
  const load=useCallback(async()=>{try{const [variantRows,templateRows]=await Promise.all([sellerRequest<Variant[]>(`/products/${productId}/variants`),sellerRequest<Template[]>("/print-area-templates")]);setVariants(variantRows);setTemplates(templateRows);}catch(error){setMessage((error as Error).message);}},[productId]);
  useEffect(()=>{void load();},[load]);
  async function updateVariant(event:FormEvent<HTMLFormElement>,variant:Variant){event.preventDefault();const data=new FormData(event.currentTarget);try{await sellerRequest(`/products/${productId}/variants/${variant.id}`,{method:"PATCH",body:JSON.stringify({...variant,stock_quantity:Number(data.get("stock_quantity")),price_adjustment:Number(data.get("price_adjustment")),active:data.get("active")==="on"})});setMessage(`Inventory updated for ${variant.sku}.`);await load();}catch(error){setMessage((error as Error).message);}}
  async function applyTemplate(id:string){try{await sellerRequest(`/print-area-templates/${id}/copy`,{method:"POST",body:JSON.stringify({product_id:productId})});setMessage("Print-area template applied.");}catch(error){setMessage((error as Error).message);}}
  return <section className="admin-form-section seller-production-tools"><h2>Inventory management</h2>{variants.map(variant=><form className="inline-config-form" key={variant.id} onSubmit={event=>void updateVariant(event,variant)}><strong>{variant.sku}</strong><label>Stock<input className="field" name="stock_quantity" type="number" min="0" defaultValue={variant.stock_quantity}/></label><label>Price adjustment<input className="field" name="price_adjustment" type="number" min="0" step="0.01" defaultValue={variant.price_adjustment}/></label><label className="check-label"><input name="active" type="checkbox" defaultChecked={variant.active}/>Active</label><button className="btn btn-secondary">Update variant</button></form>)}<h2>Approved print-area templates</h2>{templates.length?<div className="template-list">{templates.map(template=><article key={template.id}><div><strong>{template.name}</strong><small>{template.areas.length} configured print area{template.areas.length===1?"":"s"}</small></div><button className="btn btn-secondary" type="button" onClick={()=>void applyTemplate(template.id)}>Apply template</button></article>)}</div>:<p>No approved templates are available for this product category.</p>}{message&&<p className="account-message" role="status">{message}</p>}</section>;
}
