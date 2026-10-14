"use client";
import Link from "next/link";
import {Heart,ArrowUpRight} from "lucide-react";
import {useEffect,useRef,useState} from "react";
import {ProductImage} from "@/components/product-image";
import type {Product} from "@/lib/types";
import {getWishlistSnapshot,toggleWishlist} from "@/lib/wishlist-api";
import { WISHLIST_UPDATED_EVENT } from "@/lib/storefront-state";
export function ProductCard({product}:{product:Product;index?:number}) {
 const [saved,setSaved]=useState(false);
 const [busy,setBusy]=useState(false),[error,setError]=useState("");
 const pending=useRef(false);
 useEffect(()=>{
  let active=true;
  const refresh=()=>{void getWishlistSnapshot().then(data=>{if(active)setSaved(data.ids.includes(product.id));}).catch(()=>undefined);};
  refresh(); window.addEventListener(WISHLIST_UPDATED_EVENT,refresh); window.addEventListener("storage",refresh);
  return()=>{active=false;window.removeEventListener(WISHLIST_UPDATED_EVENT,refresh);window.removeEventListener("storage",refresh);};
 },[product.id]);
 async function favourite(){if(pending.current)return;pending.current=true;setBusy(true);setError("");try{setSaved(await toggleWishlist(product.id,saved));}catch{setError("Could not update wishlist. Please try again.");}finally{pending.current=false;setBusy(false);}}
 const colours=[...new Set(product.variants?.filter(v=>v.active).map(v=>v.colour).filter(Boolean))];
 const compareAt=Number(product.compare_at_price??0),price=Number(product.starting_price),discount=compareAt>price?Math.round((1-price/compareAt)*100):0;
 const href=`/products/${product.slug}`;
 return <article className="product-card premium-product-card" data-responsive-card="product">
  <Link prefetch={false} className="product-art product-photo" href={href}><ProductImage src={product.media[0]?.url} alt={product.media[0]?.alt??`${product.name} image unavailable`} crop={product.media[0]?.crop} sizes="(max-width:650px) 50vw, (min-width:1101px) 220px, 33vw"/>{product.is_demo?<span className="demo-preview-flag">Demo preview</span>:<>{product.customizable&&<span className="product-flag">Personalise</span>}{product.bulk_available&&<span className="bulk-flag">Bulk available</span>}{discount>0&&<span className="discount-flag">{discount}% off</span>}</>}</Link>
  {!product.is_demo&&<button className="wish-button" aria-pressed={saved} aria-label={`Save ${product.name}`} disabled={busy} onClick={()=>void favourite()}><Heart size={17} fill={saved?"currentColor":"none"}/></button>}
  <div className="product-copy"><Link prefetch={false} href={href}><h3 title={product.name}>{product.name}</h3></Link>{product.seller&&<Link prefetch={false} className="product-seller" href={`/stores/${product.seller.id}`}>{product.seller.shop_name}</Link>}<p>{product.short_description||product.description}</p>{!product.is_demo&&colours.length>0&&<div className="real-swatches">{colours.slice(0,5).map(c=><span key={c} title={c} aria-label={c} style={{backgroundColor:c.toLowerCase()}}/>)}<small>{colours.length} colours</small></div>}<div className="product-bottom">{product.is_demo?<small>Example only · Not available to purchase</small>:<><div className="price"><small>From </small>₹{price.toLocaleString("en-IN")}{compareAt>price?<del>₹{compareAt.toLocaleString("en-IN")}</del>:null}</div><Link prefetch={false} className="round-arrow" aria-label={`Customise ${product.name}`} href={href}><ArrowUpRight size={17}/></Link></>}</div>{!product.is_demo&&(product.minimum_quantity??1)>1&&<small>Minimum {product.minimum_quantity} units</small>}<Link prefetch={false} className="quick-button" href={href}>{product.is_demo?"View preview":product.customizable?"Customise":"View product"}</Link>{error&&<span className="wishlist-error" role="alert">{error}</span>}</div>
 </article>;
}
