import type { CSSProperties } from "react";
import Image from "next/image";
import type { DesignLayer, DesignState } from "./design-state";
import type { PrintArea } from "@/lib/types";

export function DesignCanvas({ state, onSelect, onMove }: { state: DesignState; onSelect: (id: string) => void; onMove?: (id: string, x: number, y: number) => void }) {
  const layers = state.views[state.activeView]?.layers ?? [];
  return <div className="design-canvas" role="application" aria-label={`${state.activeView} design canvas`}>{layers.map(layer => <button key={layer.id} type="button" aria-pressed={state.selectedLayerId === layer.id} onPointerDown={event => { onSelect(layer.id); event.currentTarget.setPointerCapture(event.pointerId); }} onPointerMove={event => { if (!event.currentTarget.hasPointerCapture(event.pointerId)) return; const bounds = event.currentTarget.parentElement?.getBoundingClientRect(); if (bounds) onMove?.(layer.id, (event.clientX - bounds.left) / bounds.width - layer.width / 2, (event.clientY - bounds.top) / bounds.height - layer.height / 2); }} onPointerUp={event => event.currentTarget.releasePointerCapture(event.pointerId)} style={{ left: `${layer.x * 100}%`, top: `${layer.y * 100}%`, width: `${layer.width * 100}%`, height: `${layer.height * 100}%`, transform: `rotate(${layer.rotation}deg)`, color: layer.fill, fontFamily: layer.fontFamily } as CSSProperties}>{layer.kind === "text" ? layer.text : layer.assetUrl ? <Image src={layer.assetUrl} alt="Uploaded design layer" fill unoptimized style={{objectFit:"contain"}}/> : <span>Image layer</span>}</button>)}</div>;
}

export function defaultTextLayer(id: string, bounds?: PrintArea["position"]): DesignLayer {
  return { id, kind: "text", x: bounds ? bounds.left + bounds.width * .1 : .25, y: bounds ? bounds.top + bounds.height * .35 : .35, width: bounds ? bounds.width * .8 : .5, height: bounds ? bounds.height * .2 : .15, rotation: 0, text: "Your text", fill: "#173f35", fontFamily: "Manrope" };
}
