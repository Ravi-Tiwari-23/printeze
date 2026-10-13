import type { CSSProperties } from "react";
import type { DesignLayer, DesignState } from "./design-state";

export function DesignCanvas({ state, onSelect, onMove }: { state: DesignState; onSelect: (id: string) => void; onMove?: (id: string, x: number, y: number) => void }) {
  const layers = state.views[state.activeView]?.layers ?? [];
  return <div className="design-canvas" role="application" aria-label={`${state.activeView} design canvas`}>{layers.map(layer => <button key={layer.id} type="button" aria-pressed={state.selectedLayerId === layer.id} onPointerDown={event => { onSelect(layer.id); event.currentTarget.setPointerCapture(event.pointerId); }} onPointerMove={event => { if (!event.currentTarget.hasPointerCapture(event.pointerId)) return; const bounds = event.currentTarget.parentElement?.getBoundingClientRect(); if (bounds) onMove?.(layer.id, (event.clientX - bounds.left) / bounds.width - layer.width / 2, (event.clientY - bounds.top) / bounds.height - layer.height / 2); }} onPointerUp={event => event.currentTarget.releasePointerCapture(event.pointerId)} style={{ left: `${layer.x * 100}%`, top: `${layer.y * 100}%`, width: `${layer.width * 100}%`, height: `${layer.height * 100}%`, transform: `rotate(${layer.rotation}deg)`, color: layer.fill, fontFamily: layer.fontFamily } as CSSProperties}>{layer.kind === "text" ? layer.text : layer.assetUrl ? <img src={layer.assetUrl} alt="Uploaded design layer"/> : <span>Image layer</span>}</button>)}</div>;
}

export function defaultTextLayer(id: string): DesignLayer {
  return { id, kind: "text", x: .25, y: .35, width: .5, height: .15, rotation: 0, text: "Your text", fill: "#173f35", fontFamily: "Manrope" };
}
