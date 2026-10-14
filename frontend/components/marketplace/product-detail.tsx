import type { Product, ProductEngagement } from "@/lib/types";
import { ProductCard } from "@/components/product-card";
import { ProductGallery } from "./product-gallery";
import { PurchasePanel } from "./purchase-panel";
import { ProductInfoTabs } from "./product-info-tabs";

const emptyEngagement: ProductEngagement = { average_rating: null, review_count: 0, reviews: [], questions: [] };

export function MarketplaceProductDetail({ product, related = [], engagement = emptyEngagement }: { product: Product; related?: Product[]; engagement?: ProductEngagement }) {
  return <div className="premium-product-page"><div className="marketplace-product-layout"><ProductGallery product={product}/><PurchasePanel product={product} engagement={engagement}/></div><ProductInfoTabs product={product} engagement={engagement}/>{!product.is_demo && <section className="premium-product-extra" aria-label="Additional product details"><article><h2>Quantity pricing</h2><p>{product.price_tiers.length ? product.price_tiers.map(tier => `${tier.min_quantity}+ from ₹${tier.unit_price}`).join(" · ") : "Your live price updates with quantity and options."}</p></article><article><h2>Customer questions</h2>{engagement.questions.length ? engagement.questions.map(question => <p key={question.id}><strong>{question.question}</strong> {question.answer ?? "Awaiting an answer."}</p>) : <p>No approved customer questions yet.</p>}</article></section>}{related.length > 0 && <section className="related-section"><div className="section-heading"><div><span className="kicker">Related products</span><h2>More ways to print your idea</h2></div></div><div className="product-grid four-up">{related.map(item => <ProductCard product={item} key={item.id}/>)}</div></section>}</div>;
}
