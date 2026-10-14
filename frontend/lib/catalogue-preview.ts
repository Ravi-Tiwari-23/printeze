// Navigation suggestions only. These are collection links, never product records.
export type CataloguePreview = { label: string; keywords: string[]; href: string; description: string };

export const cataloguePreviews: readonly CataloguePreview[] = [
  { label: "Custom T-shirts and apparel", keywords: ["t-shirt", "shirt", "apparel", "clothing"], href: "/custom-t-shirts", description: "Explore custom apparel" },
  { label: "Printed mugs", keywords: ["mug", "drinkware", "cup"], href: "/personalised-mugs", description: "Explore personalised mugs" },
  { label: "Custom caps", keywords: ["cap", "hat", "headwear"], href: "/custom-caps", description: "Explore custom headwear" },
  { label: "College ID cards", keywords: ["id", "card", "college", "school"], href: "/id-card-printing", description: "Explore ID card printing" },
  { label: "Personalised gifts", keywords: ["gift", "personalised", "personalized"], href: "/personalised-gifts", description: "Explore gift ideas" },
  { label: "Bulk printing", keywords: ["bulk", "institution", "corporate", "business"], href: "/bulk", description: "Request a bulk quote" },
];

export function matchingCataloguePreviews(query: string): CataloguePreview[] {
  const term = query.trim().toLowerCase();
  if (!term) return [];
  return cataloguePreviews.filter(item => `${item.label} ${item.keywords.join(" ")}`.toLowerCase().includes(term)).slice(0, 4);
}
