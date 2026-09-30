import type { Metadata } from "next";
import { CollectionPage } from "@/components/collection-page";
import { getProducts } from "@/lib/api";
export const metadata:Metadata={title:"Personalised gifts",description:"Create thoughtful personalised gifts for birthdays, anniversaries, friends, family and employees."};
export const dynamic="force-dynamic";
export default async function Page(){const products=(await getProducts()).filter(item=>item.collections.includes("gifts")||item.category_name==="Personalised Gifts");return <CollectionPage eyebrow="Gifts made personal" title="Give them something only you could make." description="Add a name, photograph, message or share your idea with our design team." products={products}/>}
