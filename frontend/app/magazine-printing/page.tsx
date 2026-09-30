import type { Metadata } from "next";
import { CollectionPage } from "@/components/collection-page";
import { getProducts } from "@/lib/api";
export const metadata:Metadata={title:"Magazine printing",description:"A4 and A5 magazine printing with flexible paper, cover and binding options."};
export const dynamic="force-dynamic";
export default async function Page(){const products=(await getProducts()).filter(item=>item.preview_kind==="magazine");return <CollectionPage eyebrow="Editorial print" title="Stories deserve a considered finish." description="Upload a print-ready PDF or ask our team to help design your magazine." products={products} bulk/>}
