"use client";
import Image from "next/image";
import {useState} from "react";
import type {ImageCrop} from "@/lib/types";

export function ProductImage({src,alt,crop,priority=false,sizes="50vw"}:{src?:string;alt:string;crop?:ImageCrop;priority?:boolean;sizes?:string}) {
 const [failed,setFailed]=useState(false);
 const catalogueNames=["White Ceramic Mug","Black Mug","Color Handle Mug","Magic Mug","Regular Cotton T-Shirt","Premium Cotton T-Shirt","Oversized T-Shirt","Polo T-Shirt","Classic Cap","Premium Cap","PVC ID Card","ID Card + Lanyard Combo","A4 Magazine","A5 Magazine","A5 Flyer","A4 Flyer","Tri-fold Brochure","Birthday Mug","Couple Mug Set","Photo Mug","Personalized T-Shirt","Gift Combo","School ID Card Pack","College Fest T-Shirts","Corporate Polo T-Shirts","Employee Welcome Kit","Event Merchandise Kit"];
 const catalogueIndex=catalogueNames.findIndex(name=>alt.startsWith(name));
 const columns=4;
 const rows=catalogueIndex>=16?3:4;
 const position=catalogueIndex>=16?catalogueIndex-16:catalogueIndex;
 const inferredCrop=catalogueIndex>=0&&src?.includes("catalog-sheet")?{x:(position%columns)/columns,y:Math.floor(position/columns)/rows,width:1/columns,height:1/rows}:undefined;
 const activeCrop=crop??inferredCrop;
 const cropStyle=activeCrop?{
  transform:`scale(${1/activeCrop.width}, ${1/activeCrop.height}) translate(${-100*activeCrop.x}%, ${-100*activeCrop.y}%)`,
  transformOrigin:"top left",
 }:undefined;
 return src&&!failed?<Image src={src} alt={alt} fill sizes={sizes} priority={priority} style={cropStyle} onError={()=>setFailed(true)}/>:<div className="image-fallback" role="img" aria-label={alt}>Product photography<br/><small>Coming soon</small></div>;
}
