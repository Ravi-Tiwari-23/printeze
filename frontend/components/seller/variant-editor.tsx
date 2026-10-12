type Variant = { id?: string; sku: string; colour: string; size: string; material: string; stock_quantity: number };

export function VariantEditor({ variants }: { variants: Variant[] }) {
  return <section className="admin-form-section"><h2>Product variants</h2><p>Maintain a unique SKU, colour, size, material and stock count for every option.</p>{variants.map(variant => <article className="admin-repeat-row" key={variant.id ?? variant.sku}><strong>{variant.sku}</strong><span>{variant.colour}</span><span>{variant.size}</span><span>{variant.material}</span><span>{variant.stock_quantity} in stock</span><button type="button">Edit</button></article>)}<button className="btn btn-secondary" type="button">Add variant</button></section>;
}
