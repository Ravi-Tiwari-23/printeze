import Link from "next/link";
import { notFound } from "next/navigation";
import { ProductEditor } from "@/components/editor/product-editor";
import { getProduct } from "@/lib/api";

export default async function CustomizeProductPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const product = await getProduct(slug);
  if (!product) notFound();
  return <main className="detail"><div className="wrap"><div className="crumb"><Link href={`/products/${slug}`}>← Product details</Link></div><ProductEditor product={product}/></div></main>;
}
