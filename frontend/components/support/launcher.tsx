import Link from "next/link";
import {MessageCircle} from "lucide-react";

export function SupportLauncher(){return <Link prefetch={false} className="support-launcher" href="/support/chat" aria-label="Open Help and Support"><MessageCircle size={22}/><span>Help & Support</span></Link>;}
