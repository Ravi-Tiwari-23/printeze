import type { CSSProperties } from "react";
import type { DesignLayer, DesignState } from "./design-state";

export function DesignCanvas({ state, onSelect }: { state: DesignState; onSelect: (id: string) => void }) {
  const layers = state.views[state.activeView]?.layers ?? [];
  return <div className="design-canvas" role="application" aria-label={`${state.activeView} design canvas`}>{layers.map(layer => <button key={layer.id} type="button" aria-pressed={state.selectedLayerId === layer.id} onClick={() => onSelect(layer.id)} style={{ left: `${layer.x * 100}%`, top: `${layer.y * 100}%`, width: `${layer.width * 100}%`, height: `${layer.height * 100}%`, transform: `rotate(${layer.rotation}deg)`, color: layer.fill, fontFamily: layer.fontFamily } as CSSProperties}>{layer.kind === "text" ? layer.text : <span>Image layer</span>}</button>)}</div>;
}

export function defaultTextLayer(id: string): DesignLayer {
  return { id, kind: "text", x: .25, y: .35, width: .5, height: .15, rotation: 0, text: "Your text", fill: "#173f35", fontFamily: "Manrope" };
}
