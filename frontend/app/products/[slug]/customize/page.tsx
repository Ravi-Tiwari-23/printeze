import Link from "next/link";
import { notFound } from "next/navigation";
import { ProductEditor } from "@/components/editor/product-editor";
import { getProduct } from "@/lib/api";

export default async function CustomizeProductPage({ params, searchParams }: { params: Promise<{ slug: string }>; searchParams: Promise<{ design?: string; variant?: string }> }) {
  const { slug } = await params;
  const { design, variant } = await searchParams;
  const product = await getProduct(slug);
  if (!product || product.is_demo) notFound();
  return <main className="detail"><div className="wrap"><div className="crumb"><Link href={`/products/${slug}`}>← Product details</Link></div><ProductEditor product={product} initialDesignId={design} initialVariantId={variant}/></div></main>;
}
