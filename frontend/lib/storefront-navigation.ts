export type StorefrontNavigationItem = { label: string; href: string };

export const primaryNavigation: ReadonlyArray<StorefrontNavigationItem> = [
  { label: "Catalogue", href: "/catalogue" },
  { label: "All Products", href: "/shop" },
  { label: "T-Shirts", href: "/custom-t-shirts" },
  { label: "Mugs", href: "/personalised-mugs" },
  { label: "Caps", href: "/custom-caps" },
  { label: "ID Cards", href: "/id-card-printing" },
  { label: "Posters & Print", href: "/category/marketing-print" },
  { label: "Magazines", href: "/magazine-printing" },
  { label: "Gift Ideas", href: "/personalised-gifts" },
  { label: "Design With Us", href: "/#personalize" },
  { label: "Bulk Orders", href: "/bulk" },
];
