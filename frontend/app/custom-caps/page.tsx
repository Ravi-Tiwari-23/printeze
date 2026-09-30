import type { Metadata } from "next";
import { CollectionPage } from "@/components/collection-page";
import { getProducts } from "@/lib/api";
export const metadata:Metadata={title:"Custom caps",description:"Print or embroider custom caps with names, logos and artwork."};
export const dynamic="force-dynamic";
export default async function Page(){const products=(await getProducts()).filter(item=>item.preview_kind==="cap");return <CollectionPage eyebrow="Custom headwear" title="Top off the idea." description="Choose a style, placement and print method, then preview text or upload your logo." products={products} bulk/>}
