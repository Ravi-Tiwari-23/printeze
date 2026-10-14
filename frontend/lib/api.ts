import type { BulkSolution, Category, Collection, Product, ProductEngagement } from "@/lib/types";

import { API_BASE_URL } from "@/lib/api-config";
const apiUrl = API_BASE_URL;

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

export async function getProductPage(query: string): Promise<{ items: Product[]; total: number }> {
  const response = await fetch(`${apiUrl}/products/?${query}`, { cache: "no-store" });
  if (!response.ok) throw new Error(`Catalogue request failed: ${response.status}`);
  return response.json();
}

export async function getCatalogueOverview(): Promise<{ status: "ready" | "unavailable"; categories: Category[]; products: Product[] }> {
  try {
    const [categoriesResponse, productPage] = await Promise.all([
      fetch(`${apiUrl}/categories/`, { cache: "no-store" }),
      getProductPage("page_size=6"),
    ]);
    if (!categoriesResponse.ok) throw new Error(`Categories request failed: ${categoriesResponse.status}`);
    return { status: "ready", categories: await categoriesResponse.json(), products: productPage.items };
  } catch {
    return { status: "unavailable", categories: [], products: [] };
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

export async function getProductEngagement(slug:string):Promise<ProductEngagement> {
 try {
  const response=await fetch(`${apiUrl}/products/${encodeURIComponent(slug)}/engagement`,{cache:"no-store"});
  if(response.ok)return response.json();
 } catch { /* Render an honest empty state if engagement data is unavailable. */ }
 return {average_rating:null,review_count:0,reviews:[],questions:[]};
}
