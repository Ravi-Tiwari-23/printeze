import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { CollectionPage } from "@/components/collection-page";
import { getCollections, getProducts } from "@/lib/api";

export async function generateMetadata({params}:{params:Promise<{slug:string}>}):Promise<Metadata>{const {slug}=await params;const collection=(await getCollections()).find(item=>item.slug===slug);return collection?{title:collection.name,description:collection.description}:{}}
export default async function GiftCollection({params}:{params:Promise<{slug:string}>}){const {slug}=await params;const [collections,allProducts]=await Promise.all([getCollections(),getProducts()]);const collection=collections.find(item=>item.slug===slug);if(!collection)notFound();const products=allProducts.filter(item=>collection.product_slugs.includes(item.slug));return <CollectionPage eyebrow="Gifts made personal" title={collection.name} description={collection.description} products={products}/>}
