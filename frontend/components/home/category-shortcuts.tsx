import Link from "next/link";
import { BookOpen, Boxes, ContactRound, Gift, Lightbulb, Coffee, Shirt, Smile, Image as ImageIcon } from "lucide-react";
import type { Category, Product } from "@/lib/types";

// Short labels describe configured catalogue families, never invented products.
function CapIcon() { return <svg viewBox="0 0 48 48" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="M9 29v-8a14 14 0 0 1 28 0v8M9 29c9-4 19-4 28 0l7 7c-12 4-25 0-35-7ZM23 7v19"/><path d="M9 29 4 33l9 2"/></svg>; }
const shortcuts = [
  { slugs: ["t-shirts", "apparel"], label: "T-Shirts", icon: Shirt, href: "/custom-t-shirts" },
  { slugs: ["ceramic-mugs", "drinkware"], label: "Mugs", icon: Coffee, href: "/personalised-mugs" },
  { slugs: ["headwear"], label: "Caps", icon: CapIcon, href: "/custom-caps" },
  { slugs: ["id-cards", "identification-products"], label: "ID Cards", icon: ContactRound, href: "/id-card-printing" },
  { slugs: ["posters", "marketing-print"], label: "Posters & Print", icon: ImageIcon, href: "/category/marketing-print" },
  { slugs: ["magazines", "print"], label: "Magazines", icon: BookOpen, href: "/magazine-printing" },
  { slugs: ["stickers"], label: "Stickers", icon: Smile, href: "/category/stickers" },
  { slugs: ["gifts", "personalized-gifts"], label: "Gift Items", icon: Gift, href: "/personalised-gifts" },
  { slugs: ["bulk", "corporate-institutional"], label: "Bulk Orders", icon: Boxes, href: "/bulk" },
];

export function CategoryShortcuts({ categories }: { categories: Category[]; products: Product[] }) {
  const active = categories.filter(category => category.active !== false);
  if (!active.length) return <div className="category-discovery"><nav className="category-shortcuts" aria-label="Explore printing ideas">{shortcuts.filter(item => !item.href.startsWith("/category/")).map(({ label, icon: Icon, href }) => <Link prefetch={false} href={href} key={href}><span className="category-shortcut-image"><Icon aria-hidden="true"/></span><strong>{label}</strong></Link>)}</nav><p>Categories are being prepared. Explore our printing ideas while the catalogue is unavailable.</p></div>;

  const selected = shortcuts.flatMap(shortcut => {
    const category = shortcut.slugs.map(slug => active.find(item => item.slug === slug)).find(Boolean);
    return category ? [{ ...shortcut, category }] : [];
  });
  return <div className="category-shortcuts" data-mobile-scroll="categories" aria-label="Product categories">
    {selected.length ? selected.map(({ category, label, icon: Icon, href }) => <Link prefetch={false} href={href} key={category.id}><span className="category-shortcut-image"><Icon aria-hidden="true"/></span><strong>{label}</strong></Link>) : active.slice(0, 9).map(category => <Link prefetch={false} href={`/category/${category.slug}`} key={category.id}><span className="category-shortcut-image"><Gift aria-hidden="true"/></span><strong>{category.name}</strong></Link>)}
    <Link prefetch={false} href="/#personalize"><span className="category-shortcut-image"><Lightbulb aria-hidden="true"/></span><strong>Design With Us</strong></Link>
  </div>;
}
