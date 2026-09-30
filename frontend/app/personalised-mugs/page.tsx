import type { Metadata } from "next";
import { CollectionPage } from "@/components/collection-page";
import { getProducts } from "@/lib/api";
export const metadata:Metadata={title:"Personalised mugs",description:"Shop custom ceramic, black, magic and photo mugs with live personalisation."};
export const dynamic="force-dynamic";
export default async function Page(){const products=(await getProducts()).filter(item=>item.preview_kind==="mug");return <CollectionPage eyebrow="Personalised drinkware" title="A mug made for their everyday." description="Choose the finish, add text or upload artwork and preview it before ordering." products={products}/>}
