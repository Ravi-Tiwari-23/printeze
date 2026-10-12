import { PrintJobDetailLoader } from "@/components/seller/print-job-detail";
import { SellerShell } from "@/components/seller/seller-shell";

export default async function SellerPrintJobPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <SellerShell><PrintJobDetailLoader jobId={id} /></SellerShell>;
}
