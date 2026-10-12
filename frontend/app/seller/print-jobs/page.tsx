import { PrintJobList } from "@/components/seller/print-job-list";
import { SellerShell } from "@/components/seller/seller-shell";

export default function SellerPrintJobsPage() {
  return <SellerShell><header className="seller-page-head"><div><span className="kicker">Production queue</span><h1>Print jobs</h1><p>Review artwork, download production files and move confirmed orders through fulfilment.</p></div></header><PrintJobList /></SellerShell>;
}
