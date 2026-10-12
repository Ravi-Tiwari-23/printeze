import type { Product } from "@/lib/types";
import { ProductCard } from "@/components/product-card";
import { ProductGallery } from "./product-gallery";
import { PurchasePanel } from "./purchase-panel";

export function MarketplaceProductDetail({ product, related = [] }: { product: Product; related?: Product[] }) {
  return <><div className="marketplace-product-layout"><ProductGallery product={product}/><PurchasePanel product={product}/></div><section className="product-information"><h2>Product and print details</h2><p>{product.description}</p><details><summary>Print areas and artwork</summary><p>{product.print_areas?.map(area => `${area.view ?? area.name}: ${area.name}`).join(" · ") || "Available options appear in the customisation studio."}</p></details><details><summary>Quantity pricing</summary><p>{product.price_tiers.length ? product.price_tiers.map(tier => `${tier.min_quantity}+ from ₹${tier.unit_price}`).join(" · ") : "Your live price updates with quantity and options."}</p></details><details><summary>Production and delivery</summary><p>Delivery timing is checked for your PIN code. Approved artwork is used for production.</p></details></section>{related.length > 0 && <section className="related-section"><div className="section-heading"><div><span className="kicker">Related products</span><h2>More ways to print your idea</h2></div></div><div className="product-grid four-up">{related.map(item => <ProductCard product={item} key={item.id}/>)}</div></section>}</>;
}
