import { SellerProductForm } from "@/components/seller/product-form";
import { SellerShell } from "@/components/seller/seller-shell";

export default function NewSellerProductPage() {
  return <SellerShell><span className="kicker">Seller products</span><h1>Add a product</h1><p>Start with an approved category, core product information and pricing.</p><SellerProductForm categories={[]} /></SellerShell>;
}
