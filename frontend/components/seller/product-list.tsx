import Link from "next/link";

type SellerProduct = { id: string; name: string; slug: string; status: string; starting_price: number; category_name: string };

export function SellerProductList({ products }: { products: SellerProduct[] }) {
  if (!products.length) return <section className="seller-empty"><h2>No seller products yet</h2><p>Create a draft in one of your approved categories.</p><Link className="btn btn-primary" href="/seller/products/new">Add product</Link></section>;
  return <div className="seller-product-list">{products.map(product => <article key={product.id}><div><small>{product.category_name}</small><h2>{product.name}</h2><span>{product.status}</span></div><strong>₹{product.starting_price}</strong><Link href={`/seller/products/${product.id}/edit`}>Edit listing</Link></article>)}</div>;
}
