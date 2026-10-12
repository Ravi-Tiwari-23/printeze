export type StorefrontNavigationItem = { label: string; href: string };

export const primaryNavigation: ReadonlyArray<StorefrontNavigationItem> = [
  { label: "All Products", href: "/shop" },
  { label: "Personalised Gifts", href: "/personalised-gifts" },
  { label: "Apparel", href: "/category/apparel" },
  { label: "Drinkware", href: "/category/drinkware" },
  { label: "Printing Services", href: "/category/print" },
  { label: "Corporate", href: "/bulk/corporate" },
  { label: "Schools & Colleges", href: "/bulk/schools-colleges" },
  { label: "Design Your Own", href: "/#personalize" },
  { label: "Bulk Orders", href: "/bulk" },
];
