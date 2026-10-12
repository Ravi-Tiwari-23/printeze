import Link from "next/link";

type BrandLogoProps = {
  variant?: "light" | "dark";
  compact?: boolean;
  className?: string;
};

export function BrandLogo({ variant = "light", compact = false, className = "" }: BrandLogoProps) {
  return (
    <Link aria-label="Printezy.shop" className={`brand-logo brand-logo-${variant} ${compact ? "brand-logo-compact" : ""} ${className}`.trim()} href="/">
      <svg aria-hidden="true" data-brand-mark="gift" viewBox="0 0 48 48">
        <path className="brand-gift-box" d="M7 20h34v22H7z" />
        <path className="brand-gift-lid" d="M4 14h40v9H4z" />
        <path className="brand-gift-ribbon" d="M21 14h6v28h-6z" />
        <path className="brand-gift-bow" d="M24 14C15 14 12 9 14 5c2-4 9-1 10 9Zm0 0c9 0 12-5 10-9-2-4-9-1-10 9Z" />
      </svg>
      {!compact && <span className="brand-wordmark">Printezy<span>.shop</span></span>}
    </Link>
  );
}
