import { CustomerOrderDetail } from "@/components/account/customer-orders";

export default async function CustomerOrderPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <main className="account-route section"><div className="wrap"><CustomerOrderDetail orderId={id} /></div></main>;
}
