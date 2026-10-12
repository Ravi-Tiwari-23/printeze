type Seller = {id:string;shop_name:string;owner_name:string;email_verified:boolean;status:string;categories:string[]};
export function SellerApprovals({sellers}:{sellers:Seller[]}) {
  return <section><h2>Seller approvals</h2>{sellers.map(seller=><article className="admin-request" key={seller.id}><h3>{seller.shop_name}</h3><p>{seller.owner_name} · {seller.email_verified ? "Email verified" : "Email pending"}</p><p>{seller.categories.join(", ")}</p><div className="route-actions"><button className="btn btn-primary">Approve</button><button className="btn btn-secondary">Reject</button></div></article>)}</section>;
}
