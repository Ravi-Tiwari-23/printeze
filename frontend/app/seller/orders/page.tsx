import { SellerOrders } from "@/components/seller/seller-orders";
import { SellerShell } from "@/components/seller/seller-shell";

export default function SellerOrdersPage() {
  return <SellerShell><span className="kicker">Seller operations</span><h1>Assigned orders</h1><p>Only order lines assigned to your shop are shown. Customer contact details remain protected.</p><SellerOrders/></SellerShell>;
}
