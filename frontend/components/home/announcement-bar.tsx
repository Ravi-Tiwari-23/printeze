import Link from "next/link";

export function AnnouncementBar() {
  return <div className="announcement-bar"><div className="wrap announcement-inner"><span>Custom Printing for Schools, Colleges, Businesses & Individuals</span><Link href="/account/orders">Track Order</Link><Link href="/help">Help</Link><Link href="/support/chat">Contact</Link></div></div>;
}
