import type { Metadata } from "next";
import { WishlistView } from "@/components/wishlist-view";
import { getProducts } from "@/lib/api";

export const metadata: Metadata = { title: "Wishlist", description: "Products saved for later at Printezy.shop." };
export const dynamic = "force-dynamic";

export default async function WishlistPage() {
  const products = await getProducts("page_size=100");
  return <main className="wrap section"><div className="section-heading"><div><span className="kicker">Saved products</span><h1>Your Wishlist</h1><p>Your current device wishlist is preserved. Account syncing arrives in the customer marketplace phase.</p></div></div><WishlistView products={products}/></main>;
}
