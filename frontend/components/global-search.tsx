"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useId, useRef, useState } from "react";
import { Search, X } from "lucide-react";
import { API_BASE_URL } from "@/lib/api-config";
import { matchingCataloguePreviews } from "@/lib/catalogue-preview";
import type { Product } from "@/lib/types";

const examples = ["custom T-shirts", "printed mugs", "caps", "college ID cards", "bulk printing"];

export function GlobalSearch({ onNavigate }: { onNavigate?: () => void }) {
  const router = useRouter();
  const listId = useId();
  const root = useRef<HTMLDivElement>(null);
  const [query, setQuery] = useState("");
  const [example, setExample] = useState(0);
  const [focused, setFocused] = useState(false);
  const [active, setActive] = useState(-1);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  const previews = matchingCataloguePreviews(query);
  const suggestions = [...previews.map(item => ({ label: item.label, description: item.description, href: item.href, preview: true })), ...products.map(item => ({ label: item.name, description: item.is_demo ? "Demo preview · Not for purchase" : item.category_name, href: `/products/${item.slug}`, preview: false }))];
  const show = focused && !!query.trim();

  useEffect(() => {
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (motion.matches || focused || query) return;
    const timer = window.setInterval(() => setExample(value => (value + 1) % examples.length), 5500);
    return () => window.clearInterval(timer);
  }, [focused, query]);

  useEffect(() => {
    const term = query.trim();
    setActive(-1);
    if (term.length < 2) return;
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setLoading(true); setError(false);
      try {
        const response = await fetch(`${API_BASE_URL}/products/?${new URLSearchParams({ q: term, page_size: "4" })}`, { signal: controller.signal });
        if (!response.ok) throw new Error("Search unavailable");
        const data: { items: Product[] } = await response.json();
        setProducts(data.items);
      } catch {
        if (!controller.signal.aborted) { setError(true); setProducts([]); }
      } finally { if (!controller.signal.aborted) setLoading(false); }
    }, 300);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [query]);

  function navigate(href: string) { setFocused(false); onNavigate?.(); router.push(href); }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (active >= 0 && suggestions[active]) navigate(suggestions[active].href);
    else if (query.trim()) navigate(`/shop?q=${encodeURIComponent(query.trim())}`);
  }

  return <div className="global-search" ref={root} onBlur={event => { if (!root.current?.contains(event.relatedTarget)) setFocused(false); }}>
    <form className="header-search" role="search" onSubmit={submit}>
      <Search size={18} aria-hidden="true"/>
      <input id="storefront-search" name="q" type="search" autoComplete="off" role="combobox" aria-label="Search products and categories" aria-autocomplete="list" aria-expanded={show} aria-controls={listId} aria-activedescendant={show && active >= 0 ? `${listId}-${active}` : undefined} placeholder={`Search for ${examples[example]}…`} value={query} onChange={event => { setQuery(event.target.value); setProducts([]); setLoading(event.target.value.trim().length >= 2); }} onFocus={() => setFocused(true)} onKeyDown={event => {
        if (event.key === "ArrowDown" && suggestions.length) { event.preventDefault(); setActive(value => (value + 1) % suggestions.length); }
        if (event.key === "ArrowUp" && suggestions.length) { event.preventDefault(); setActive(value => value <= 0 ? suggestions.length - 1 : value - 1); }
        if (event.key === "Escape") { setFocused(false); setActive(-1); }
      }}/>
      {query && <button className="search-clear" type="button" aria-label="Clear search" onClick={() => { setQuery(""); setProducts([]); setActive(-1); document.getElementById("storefront-search")?.focus(); }}><X size={16}/></button>}
      <button className="search-submit" type="submit" aria-label="Search"><Search size={20}/></button>
    </form>
    {show && <div className="search-suggestions" id={listId} role="listbox" aria-label="Search suggestions">
      {suggestions.map((item, index) => <Link key={`${item.href}-${index}`} id={`${listId}-${index}`} role="option" aria-selected={index === active} className={index === active ? "active" : ""} href={item.href} onClick={() => { setFocused(false); onNavigate?.(); }}><span>{item.label}<small>{item.preview ? "Collection preview" : item.description}</small></span></Link>)}
      {loading && <p role="status">Searching products…</p>}
      {!loading && !suggestions.length && !error && <p>No matching products or categories yet.</p>}
      {error && <p role="status">Live product results are unavailable. Collection links may still work.</p>}
      <Link className="search-all" href={`/shop?q=${encodeURIComponent(query.trim())}`} onClick={() => { setFocused(false); onNavigate?.(); }}>See all results for “{query.trim()}”</Link>
    </div>}
  </div>;
}
