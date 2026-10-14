"use client";

import Link from "next/link";
import {MessageCircle,X} from "lucide-react";
import {useEffect,useState} from "react";

const links=[
  {label:"Track my order",href:"/help?topic=order"},
  {label:"Cancel an order",href:"/help?topic=cancel"},
  {label:"Payment issue",href:"/help?topic=payment"},
  {label:"Product problem",href:"/help?topic=product"},
  {label:"Bulk order help",href:"/help?topic=bulk"},
  {label:"Something else",href:"/help"},
];

export function SupportLauncher(){
  const [open,setOpen]=useState(false);
  useEffect(()=>{const close=(event:KeyboardEvent)=>{if(event.key==="Escape")setOpen(false);};window.addEventListener("keydown",close);return()=>window.removeEventListener("keydown",close);},[]);
  return <div className="support-widget"><button className="support-launcher" type="button" aria-label="Help & Support" aria-expanded={open} aria-controls="support-widget-panel" onClick={()=>setOpen(value=>!value)}><MessageCircle size={22}/><span className="desktop-support-label">Help & Support</span><span className="mobile-support-label">Help</span></button>{open&&<div id="support-widget-panel" className="support-widget-panel" role="dialog" aria-label="Help choices"><header><strong>How can we help?</strong><button type="button" aria-label="Close help" onClick={()=>setOpen(false)}><X size={18}/></button></header><nav>{links.map(item=><Link key={item.label} onClick={()=>setOpen(false)} href={item.href}>{item.label}</Link>)}</nav><Link className="btn btn-primary" onClick={()=>setOpen(false)} href="/help">Open Help Center</Link></div>}</div>;
}
