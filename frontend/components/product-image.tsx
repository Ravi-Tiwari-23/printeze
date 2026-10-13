"use client";
import Image from "next/image";
import {useState} from "react";
import type {ImageCrop} from "@/lib/types";
import { productImageSource, resolveProductCrop } from "@/lib/product-media";

export function ProductImage({src,alt,crop,priority=false,sizes="50vw"}:{src?:string;alt:string;crop?:ImageCrop;priority?:boolean;sizes?:string}) {
 const [failed,setFailed]=useState<string | null>(null);
 const [cellAspect,setCellAspect]=useState(1);
 const catalogueNames=["White Ceramic Mug","Black Mug","Color Handle Mug","Magic Mug","Regular Cotton T-Shirt","Premium Cotton T-Shirt","Oversized T-Shirt","Polo T-Shirt","Classic Cap","Premium Cap","PVC ID Card","ID Card + Lanyard Combo","A4 Magazine","A5 Magazine","A5 Flyer","A4 Flyer","Tri-fold Brochure","Birthday Mug","Couple Mug Set","Photo Mug","Personalized T-Shirt","Gift Combo","School ID Card Pack","College Fest T-Shirts","Corporate Polo T-Shirts","Employee Welcome Kit","Event Merchandise Kit"];
 const catalogueIndex=catalogueNames.findIndex(name=>alt.startsWith(name));
 const columns=4;
 const rows=catalogueIndex>=16?3:4;
 const position=catalogueIndex>=16?catalogueIndex-16:catalogueIndex;
 const inferredCrop=catalogueIndex>=0&&src?.includes("catalog-sheet")?{x:(position%columns)/columns,y:Math.floor(position/columns)/rows,width:1/columns,height:1/rows}:undefined;
 const activeCrop=resolveProductCrop(src,crop??inferredCrop);
 const cropStyle=activeCrop?{
  transform:`scale(${1/activeCrop.width}, ${1/activeCrop.height}) translate(${-100*activeCrop.x}%, ${-100*activeCrop.y}%)`,
  transformOrigin:"top left",
 }:undefined;
 if(!src||failed===src)return <div className="image-fallback" role="img" aria-label={alt}>Product photography<br/><small>Coming soon</small></div>;
 const source=productImageSource(src);
 const picture=<Image {...source} alt={alt} fill sizes={activeCrop?"(max-width:650px) 200vw, 1200px":sizes} priority={priority} style={activeCrop?{...cropStyle,objectFit:"fill"}:undefined} onLoad={event=>{if(activeCrop)setCellAspect(event.currentTarget.naturalWidth*activeCrop.width/(event.currentTarget.naturalHeight*activeCrop.height));}} onError={()=>setFailed(src)}/>;
 // Fit the cropped cell, rather than letterboxing the entire source sheet.
 return activeCrop?<span className="catalogue-image-frame"><span style={{aspectRatio:cellAspect}}>{picture}</span></span>:picture;
}
