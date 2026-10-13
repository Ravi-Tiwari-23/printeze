import { SellerProductForm } from "@/components/seller/product-form";
import { SellerShell } from "@/components/seller/seller-shell";
import { SellerProductConfiguration } from "@/components/seller/product-configuration";
import { ProductProductionTools } from "@/components/seller/product-production-tools";

export default async function EditSellerProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <SellerShell><span className="kicker">Seller products</span><h1>Edit product</h1><SellerProductForm categories={[]} productId={id} /><SellerProductConfiguration productId={id}/><ProductProductionTools productId={id}/></SellerShell>;
}
