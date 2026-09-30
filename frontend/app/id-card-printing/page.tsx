import type { Metadata } from "next";
import { CollectionPage } from "@/components/collection-page";
import { getProducts } from "@/lib/api";
export const metadata:Metadata={title:"ID card printing",description:"PVC ID cards, lanyards and institutional identity solutions."};
export const dynamic="force-dynamic";
export default async function Page(){const products=(await getProducts()).filter(item=>item.preview_kind==="id-card");return <CollectionPage eyebrow="Identity made clear" title="Cards, lanyards and complete ID sets." description="Configure orientation and accessories for individuals, schools, colleges and companies." products={products} bulk/>}
