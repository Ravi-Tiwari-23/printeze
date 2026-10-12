import Link from "next/link";
import type { ReactNode } from "react";

type RouteShellProps = {
  eyebrow: string;
  title: string;
  description: string;
  children?: ReactNode;
};

export function RouteShell({ eyebrow, title, description, children }: RouteShellProps) {
  return (
    <main className="account-route section">
      <div className="wrap account-route-card">
        <span className="kicker">{eyebrow}</span>
        <h1>{title}</h1>
        <p>{description}</p>
        {children}
        <Link className="text-link" href="/shop">Browse products →</Link>
      </div>
    </main>
  );
}
