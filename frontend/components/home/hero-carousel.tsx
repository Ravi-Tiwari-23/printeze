"use client";

import Image from "next/image";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, Check, Pause, Play } from "lucide-react";

export const heroSlides = [
  { eyebrow: "Custom printing, made simple", title: "Your Ideas.", accent: "Our Print.", description: "Custom apparel and print for individuals, schools and businesses.", image: "/images/hero-merchandise.webp", alt: "T-shirt, mug and cap custom-printing inspiration", primary: "Explore apparel", href: "/custom-t-shirts", secondary: "Bulk enquiry", secondaryHref: "/bulk" },
  { eyebrow: "Personalised gifting", title: "Make it personal.", accent: "Make it memorable.", description: "Browse mugs and gifts you can tailor to a person or occasion.", image: "/images/products/optimized/mug-lifestyle.webp", alt: "Personalised mug design example", primary: "Explore gifts", href: "/personalised-gifts", secondary: "Browse mugs", secondaryHref: "/personalised-mugs" },
  { eyebrow: "For teams and institutions", title: "Print together.", accent: "At any scale.", description: "Plan apparel, ID cards and printed material for your organisation.", image: "/images/products/optimized/id-card.webp", alt: "ID card printing example", primary: "Bulk printing", href: "/bulk", secondary: "Request a quote", secondaryHref: "/quotes/new" },
  { eyebrow: "Design With Us", title: "An idea is enough.", accent: "Let’s create it.", description: "Share your brief and get help preparing artwork for a custom product.", image: "/images/products/optimized/shirt-lifestyle.webp", alt: "Custom T-shirt design example", primary: "Share your idea", href: "/quotes/new?design=service", secondary: "How it works", secondaryHref: "/#personalize" },
] as const;

export function HeroCarousel() {
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const [userPaused, setUserPaused] = useState(false);
  const touchStart = useRef<number | null>(null);
  const next = () => setIndex(value => (value + 1) % heroSlides.length);
  const previous = () => setIndex(value => (value + heroSlides.length - 1) % heroSlides.length);
  useEffect(() => {
    if (paused || userPaused || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const timer = window.setInterval(() => setIndex(value => (value + 1) % heroSlides.length), 5500);
    return () => window.clearInterval(timer);
  }, [paused, userPaused]);
  const slide = heroSlides[index];
  return <section className="reference-hero" aria-label="Custom printing highlights" onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)} onFocusCapture={() => setPaused(true)} onBlurCapture={event => { if (!event.currentTarget.contains(event.relatedTarget)) setPaused(false); }} onTouchStart={event => { touchStart.current = event.touches[0]?.clientX ?? null; }} onTouchEnd={event => { if (touchStart.current === null) return; const distance = event.changedTouches[0]?.clientX - touchStart.current; if (distance && Math.abs(distance) > 45) setIndex(value => (value + (distance < 0 ? 1 : heroSlides.length - 1)) % heroSlides.length); touchStart.current = null; }}>
    <div className="wrap reference-hero-grid"><div className="reference-hero-main">
      <div className="reference-hero-copy" key={slide.title}><span className="hero-kicker">{slide.eyebrow}</span><h1><span>{slide.title}</span><strong>{slide.accent}</strong></h1><p>{slide.description}</p><div className="button-row"><Link prefetch={false} className="btn btn-primary" href={slide.href}>{slide.primary} <ArrowRight/></Link><Link prefetch={false} className="btn btn-outline-light" href={slide.secondaryHref}>{slide.secondary}</Link></div>{index === 0 && <div className="hero-assurances"><span><Check/>Custom design</span><span><Check/>Single & bulk orders</span><span><Check/>Print-ready support</span></div>}</div>
      <div className={`reference-hero-image hero-image-${index}`}><Image src={slide.image} alt={slide.alt} fill priority={index === 0} sizes="(max-width: 520px) 62vw, 65vw"/></div>
      <button className="hero-arrow hero-arrow-prev" type="button" aria-label="Previous highlight" onClick={previous}><ArrowLeft/></button><button className="hero-arrow hero-arrow-next" type="button" aria-label="Next highlight" onClick={next}><ArrowRight/></button>
      <button className="hero-playback" type="button" aria-label={userPaused ? "Play highlights" : "Pause highlights"} onClick={() => setUserPaused(value => !value)}>{userPaused ? <Play size={16}/> : <Pause size={16}/>}</button>
      <div className="hero-dots" aria-label="Choose highlight">{heroSlides.map((item, dot) => <button key={item.title} type="button" aria-label={`Show highlight ${dot + 1}: ${item.title}`} aria-current={dot === index ? "true" : undefined} onClick={() => setIndex(dot)}/>)}</div>
    </div></div>
  </section>;
}
