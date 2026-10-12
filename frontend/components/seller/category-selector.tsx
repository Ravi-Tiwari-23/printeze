type Category = { slug:string; name:string; parent_name:string|null; status:string };
export function CategorySelector({categories}:{categories:Category[]}) {
  return <section className="account-route-card"><span className="kicker">My categories</span><h2>Manufacturing categories</h2>{categories.map(category=><article key={category.slug}><small>{category.parent_name}</small><strong>{category.name}</strong><span>{category.status === "APPROVED" ? "Approved" : "Requested"}</span></article>)}<button className="btn btn-secondary">Request additional categories</button></section>;
}
