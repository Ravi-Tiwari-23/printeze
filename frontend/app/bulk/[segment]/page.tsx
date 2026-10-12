import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { CollectionPage } from "@/components/collection-page";
import { getProducts } from "@/lib/api";

const pages={"schools-colleges":{title:"Printing for schools and colleges",description:"ID cards, event apparel, magazines, certificates and merchandise for learning communities.",terms:["school","college"]},corporate:{title:"Corporate print and merchandise",description:"Team apparel, onboarding kits, identity and customer-facing print for growing organisations.",terms:["corporate","company"]},events:{title:"Event printing and merchandise",description:"Coordinated apparel, badges, passes and promotional print for events of every size.",terms:["events","conference"]}} as const;
export async function generateMetadata({params}:{params:Promise<{segment:string}>}):Promise<Metadata>{const {segment}=await params;const page=pages[segment as keyof typeof pages];return page?{title:page.title,description:page.description}:{}}
export default async function BulkCollection({params}:{params:Promise<{segment:string}>}){const {segment}=await params;const page=pages[segment as keyof typeof pages];if(!page)notFound();const products=(await getProducts()).filter(item=>page.terms.some(term=>item.collections.includes(term)||item.tags.some(tag=>tag.includes(term))));return <CollectionPage eyebrow="Printezy.shop for organisations" title={page.title} description={page.description} products={products} bulk/>}
