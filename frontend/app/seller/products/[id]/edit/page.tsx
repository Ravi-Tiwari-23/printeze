import { SellerProductForm } from "@/components/seller/product-form";
import { SellerShell } from "@/components/seller/seller-shell";

export default async function EditSellerProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <SellerShell><span className="kicker">Seller products</span><h1>Edit product</h1><SellerProductForm categories={[]} productId={id} /></SellerShell>;
}
