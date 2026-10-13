"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { sellerProducts, sellerRequest } from "@/lib/seller-api";
import type { Product } from "@/lib/types";

export function SellerProductList({ products: initial }: { products?: Product[] }) {
  const [products,setProducts]=useState<Product[]|null>(initial??null); const [error,setError]=useState("");
  const load=useCallback(()=>sellerProducts().then(data=>setProducts(data.items)).catch(reason=>setError((reason as Error).message)),[]);
  useEffect(()=>{if(!initial)void load();},[initial,load]);
  async function action(id:string,kind:"duplicate"|"archive"){try{await sellerRequest(kind==="duplicate"?`/products/${id}/duplicate`:`/products/${id}`,{method:kind==="duplicate"?"POST":"DELETE"});await load();}catch(reason){setError((reason as Error).message);}}
  if(error)return <div className="seller-state" role="alert">{error}</div>;
  if(!products)return <p role="status">Loading products…</p>;
  if(!products.length)return <section className="seller-empty"><h2>No seller products yet</h2><p>Create a draft in one of your approved categories.</p><Link className="btn btn-primary" href="/seller/products/new">Add product</Link></section>;
  return <div className="seller-product-list">{products.map(product=><article key={product.id}><div><small>{product.category_name}</small><h2>{product.name}</h2><span>{product.status}</span></div><strong>₹{Number(product.starting_price).toLocaleString("en-IN")}</strong><div className="seller-row-actions"><Link href={`/seller/products/${product.id}/edit`}>Edit listing</Link><button onClick={()=>void action(product.id,"duplicate")}>Duplicate</button><button onClick={()=>void action(product.id,"archive")}>Archive</button></div></article>)}</div>;
}
