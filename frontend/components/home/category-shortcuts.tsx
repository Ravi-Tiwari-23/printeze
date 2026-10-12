import Link from "next/link";
import { ProductImage } from "@/components/product-image";
import type { Category, Product } from "@/lib/types";

export function CategoryShortcuts({ categories, products }: { categories: Category[]; products: Product[] }) {
  const preferred = ["t-shirts", "hoodies", "ceramic-mugs", "headwear", "id-cards", "pamphlets", "business-cards", "photo-gifts", "keychains", "pendants", "cushions", "corporate-welcome-kits"];
  const representativeCategory: Record<string, string> = {
    "t-shirts": "apparel", hoodies: "apparel", "ceramic-mugs": "drinkware", headwear: "headwear",
    "id-cards": "id-cards", pamphlets: "marketing-print", "business-cards": "print", "photo-gifts": "gifts",
    keychains: "gifts", pendants: "gifts", cushions: "gifts", "corporate-welcome-kits": "bulk",
  };
  const active = categories
    .filter((category) => category.active !== false)
    .sort((a, b) => {
      const aPreferred = preferred.indexOf(a.slug);
      const bPreferred = preferred.indexOf(b.slug);
      if (aPreferred >= 0 || bPreferred >= 0) return (aPreferred < 0 ? preferred.length : aPreferred) - (bPreferred < 0 ? preferred.length : bPreferred);
      return (a.sort_order ?? 0) - (b.sort_order ?? 0);
    })
    .slice(0, 12);
  if (!active.length) return <div className="empty-state">Categories are being prepared. Please check back soon.</div>;

  return <div className="category-shortcuts" data-mobile-scroll="categories" aria-label="Product categories">{active.map((category) => {
    const representative = products.find((product) => product.category_slug === (representativeCategory[category.slug] ?? category.slug) || product.category_name === category.name);
    return <Link href={`/category/${category.slug}`} key={category.id}><span className="category-shortcut-image"><ProductImage src={category.image_url ?? representative?.media[0]?.url} alt={`${category.name} category`} crop={representative?.media[0]?.crop} sizes="110px"/></span><strong>{category.name}</strong></Link>;
  })}</div>;
}
