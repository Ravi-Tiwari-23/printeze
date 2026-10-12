"use client";
import Link from "next/link";
import {Heart,ArrowUpRight} from "lucide-react";
import {useEffect,useState} from "react";
import {ProductImage} from "@/components/product-image";
import type {Product} from "@/lib/types";
import {readAnonymousWishlist,WISHLIST_STORAGE_KEY,WISHLIST_UPDATED_EVENT} from "@/lib/storefront-state";
export function ProductCard({product}:{product:Product;index?:number}) {
 const [saved,setSaved]=useState(false);
 useEffect(()=>{setSaved(readAnonymousWishlist(localStorage).includes(product.id));},[product.id]);
 function favourite(){const ids=readAnonymousWishlist(localStorage);localStorage.setItem(WISHLIST_STORAGE_KEY,JSON.stringify(saved?ids.filter(id=>id!==product.id):[...ids,product.id]));setSaved(!saved);window.dispatchEvent(new Event(WISHLIST_UPDATED_EVENT));}
 const colours=[...new Set(product.variants?.filter(v=>v.active).map(v=>v.colour).filter(Boolean))];
 const compareAt=Number(product.compare_at_price??0),price=Number(product.starting_price),discount=compareAt>price?Math.round((1-price/compareAt)*100):0;
 const href=`/products/${product.slug}`;
 return <article className="product-card premium-product-card" data-responsive-card="product"><Link className="product-art product-photo" href={href}><ProductImage src={product.media[0]?.url} alt={product.media[0]?.alt??`${product.name} image unavailable`} crop={product.media[0]?.crop} sizes="(max-width:650px) 50vw, 280px"/>{product.media[1]&&<span className="secondary-photo"><ProductImage src={product.media[1].url} alt={product.media[1].alt} crop={product.media[1].crop}/></span>}{product.customizable&&<span className="product-flag">Personalise</span>}{product.bulk_available&&<span className="bulk-flag">Bulk available</span>}{discount>0&&<span className="discount-flag">{discount}% off</span>}</Link><button className="wish-button" aria-pressed={saved} aria-label={`Save ${product.name}`} onClick={favourite}><Heart size={17} fill={saved?"currentColor":"none"}/></button><div className="product-copy"><Link href={href}><h3 title={product.name}>{product.name}</h3></Link>{product.seller&&<Link className="product-seller" href={`/stores/${product.seller.id}`}>{product.seller.shop_name}</Link>}<p>{product.short_description||product.description}</p>{colours.length>0&&<div className="real-swatches">{colours.slice(0,5).map(c=><span key={c} title={c} aria-label={c} style={{backgroundColor:c.toLowerCase()}}/>)}<small>{colours.length} colours</small></div>}<div className="product-bottom"><div className="price"><small>From </small>₹{price.toLocaleString("en-IN")}{compareAt>price?<del>₹{compareAt.toLocaleString("en-IN")}</del>:null}</div><Link className="round-arrow" aria-label={`Customise ${product.name}`} href={href}><ArrowUpRight size={17}/></Link></div>{(product.minimum_quantity??1)>1&&<small>Minimum {product.minimum_quantity} units</small>}<Link className="quick-button" href={href}>{product.customizable?"Customise":"View product"}</Link></div></article>;
}
