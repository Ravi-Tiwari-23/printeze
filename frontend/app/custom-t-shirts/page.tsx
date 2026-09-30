import type { Metadata } from "next";
import { CollectionPage } from "@/components/collection-page";
import { getProducts } from "@/lib/api";
export const metadata:Metadata={title:"Custom T-shirts",description:"Custom cotton, premium, oversized and polo T-shirts for one person or an entire team."};
export const dynamic="force-dynamic";
export default async function Page(){const products=(await getProducts()).filter(item=>item.preview_kind==="shirt");return <CollectionPage eyebrow="Custom apparel" title="Your idea, on a better T-shirt." description="Configure fit, material, placement and print method for one piece or a full team." products={products} bulk/>}
