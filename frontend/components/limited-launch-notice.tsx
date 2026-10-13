import Link from "next/link";

export function LimitedLaunchNotice() {
  return <main className="section"><div className="wrap"><h1>Coming soon</h1><p>Online checkout, new registrations and email recovery are temporarily unavailable during our limited launch.</p><Link className="btn btn-primary" href="/shop">Browse products</Link></div></main>;
}
