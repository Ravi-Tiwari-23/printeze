import type { BulkSolution, Category, Collection, Product } from "@/lib/types";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export async function getProducts(query = "page_size=24"): Promise<Product[]> {
  try {
    const response = await fetch(`${apiUrl}/products/?${query}`, { next: { revalidate: 60 } });
    if (!response.ok) return [];
    const data: { items: Product[] } = await response.json();
    return data.items;
  } catch {
    return [];
  }
}

export async function getCollections(): Promise<Collection[]> {
  try {
    const response = await fetch(`${apiUrl}/collections/`, { next: { revalidate: 60 } });
    return response.ok ? response.json() : [];
  } catch { return []; }
}

export async function getBulkSolutions(): Promise<BulkSolution[]> {
  try {
    const response = await fetch(`${apiUrl}/bulk-solutions/`, { next: { revalidate: 60 } });
    return response.ok ? response.json() : [];
  } catch { return []; }
}

export async function getCategories(): Promise<Category[]> {
  try {
    const response = await fetch(`${apiUrl}/categories/`, { next: { revalidate: 60 } });
    return response.ok ? response.json() : [];
  } catch { return []; }
}

export async function getCategory(slug: string): Promise<Category | null> {
  const categories = await getCategories();
  return categories.find((category) => category.slug === slug && category.active !== false) ?? null;
}

export async function getProduct(slug:string):Promise<Product|null> {
 const response=await fetch(`${apiUrl}/products/${encodeURIComponent(slug)}`,{cache:"no-store"});
 if(response.status===404)return null;
 if(!response.ok)throw new Error("Catalogue temporarily unavailable");
 return response.json();
}
