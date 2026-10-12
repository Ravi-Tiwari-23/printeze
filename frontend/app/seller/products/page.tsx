import { SellerProductList } from "@/components/seller/product-list";
import { SellerShell } from "@/components/seller/seller-shell";

export default function SellerProductsPage() {
  return <SellerShell><span className="kicker">Seller catalogue</span><h1>My products</h1><SellerProductList products={[]} /></SellerShell>;
}
