import Link from "next/link";

export function SavedDesigns({ designs }: { designs: Array<{ id: string; name: string; product_slug: string; version: number }> }) {
  return <section className="account-route-card"><h2>Saved designs</h2>{designs.length ? designs.map(design => <article key={design.id}><strong>{design.name}</strong><span>Version {design.version}</span><Link href={`/products/${design.product_slug}/customize?design=${design.id}`}>Reopen design</Link></article>) : <p>No saved designs yet. Your editor work can be saved and reopened here.</p>}</section>;
}
