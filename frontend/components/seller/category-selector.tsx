"use client";

import { FormEvent, useEffect, useState } from "react";
import { sellerRequest } from "@/lib/seller-api";

type Category = { slug:string; name:string; parent_name:string|null; status:string };
type Available = { id:string; slug:string; name:string; children:Available[] };
type Response = { available:Available[]; selected:Category[] };

export function CategorySelector({ categories = [] }: { categories?:Category[] }) {
  const [selected,setSelected]=useState(categories),[available,setAvailable]=useState<Available[]>([]),[requested,setRequested]=useState<string[]>([]),[message,setMessage]=useState("");
  useEffect(()=>{sellerRequest<Response>("/categories").then(data=>{setSelected(data.selected);setAvailable(data.available);}).catch(error=>setMessage((error as Error).message));},[]);
  const all=available.flatMap(parent=>parent.children.length?parent.children:[parent]);
  const selectedSlugs=new Set(selected.map(category=>category.slug));
  async function submit(event:FormEvent){event.preventDefault();try{const data=await sellerRequest<Response>("/categories/requests",{method:"POST",body:JSON.stringify({category_slugs:requested})});setSelected(data.selected);setAvailable(data.available);setRequested([]);setMessage("Category request submitted for admin approval.");}catch(error){setMessage((error as Error).message);}}
  return <section className="account-route-card"><span className="kicker">My categories</span><h1>Manufacturing categories</h1>{selected.length?<div className="seller-category-list">{selected.map(category=><article key={category.slug}><small>{category.parent_name}</small><strong>{category.name}</strong><span>{category.status === "APPROVED" ? "Approved" : "Requested"}</span></article>)}</div>:<p>No categories selected yet.</p>}<form className="seller-category-request" onSubmit={submit}><h2>Request additional categories</h2>{all.filter(category=>!selectedSlugs.has(category.slug)).map(category=><label className="check-label" key={category.slug}><input type="checkbox" checked={requested.includes(category.slug)} onChange={event=>setRequested(values=>event.target.checked?[...values,category.slug]:values.filter(value=>value!==category.slug))}/>{category.name}</label>)}<button className="btn btn-primary" disabled={!requested.length}>Submit request</button></form>{message&&<p className="account-message" role="status">{message}</p>}</section>;
}
