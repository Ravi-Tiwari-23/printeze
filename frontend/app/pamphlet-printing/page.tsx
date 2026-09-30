import type { Metadata } from "next";
import { CollectionPage } from "@/components/collection-page";
import { getProducts } from "@/lib/api";
export const metadata:Metadata={title:"Pamphlet and flyer printing",description:"Flyers, pamphlets and brochures for events, offers and local marketing."};
export const dynamic="force-dynamic";
export default async function Page(){const products=(await getProducts()).filter(item=>item.preview_kind==="flyer");return <CollectionPage eyebrow="Marketing print" title="Clear print that gets the point across." description="Choose size, paper and finish, upload final artwork or share your brief." products={products} bulk/>}
