import Link from "next/link";
import { Headphones, Mail, PackageSearch, Store } from "lucide-react";

export function AnnouncementBar() {
  return <div className="announcement-bar"><div className="wrap announcement-inner"><span>Shipping calculated at checkout</span><Link href="/bulk">Bulk orders</Link><Link href="/help"><Headphones/> Custom design support</Link><a href="mailto:support@printezy.shop"><Mail/> support@printezy.shop</a><Link href="/account/orders"><PackageSearch/> Track Order</Link><Link href="/seller/register"><Store/> Become a Seller</Link></div></div>;
}
