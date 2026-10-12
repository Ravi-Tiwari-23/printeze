"use client";

type ApprovedCategory = { id: string; name: string };

export function SellerProductForm({ categories, productId }: { categories: ApprovedCategory[]; productId?: string }) {
  return <form className="auth-form seller-product-form"><label>Name<input className="field" name="name" required minLength={2} /></label><label>URL slug<input className="field" name="slug" required pattern="[a-z0-9]+(?:-[a-z0-9]+)*" /></label><label className="full">Approved category<select className="field" name="category_id" required><option value="">Select category</option>{categories.map(category => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label><label className="full">Description<textarea className="field" name="description" required minLength={10} /></label><label>Starting price<input className="field" name="starting_price" type="number" min="0.01" step="0.01" required /></label><label>Minimum quantity<input className="field" name="minimum_quantity" type="number" min="1" defaultValue="1" required /></label><button className="btn btn-primary" type="submit">{productId ? "Save draft" : "Create draft"}</button></form>;
}
