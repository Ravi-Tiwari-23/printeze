export function BreadcrumbJsonLd({ items }: { items: readonly { name: string; path: string }[] }) {
  const origin = process.env.NEXT_PUBLIC_SITE_URL ?? "https://printezy.shop";
  const data = { "@context": "https://schema.org", "@type": "BreadcrumbList", itemListElement: items.map((item, index) => ({ "@type": "ListItem", position: index + 1, name: item.name, item: new URL(item.path, origin).toString() })) };
  return <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, "\\u003c") }} />;
}
