export type DesignLayer = {
  id: string;
  kind: "text" | "image";
  x: number;
  y: number;
  width: number;
  height: number;
  rotation: number;
  text?: string;
  printAreaId?: string;
  assetId?: string;
  assetUrl?: string;
  fill?: string;
  fontFamily?: string;
};

export type DesignSurface = { layers: DesignLayer[] };
export type DesignCore = {
  version: 1;
  productId: string;
  variantId: string | null;
  colour: string;
  activeView: string;
  selectedLayerId: string | null;
  views: Record<string, DesignSurface>;
};
export type DesignState = DesignCore & { history: DesignCore[]; future: DesignCore[] };

export type DesignAction =
  | { type: "hydrate"; design: DesignCore }
  | { type: "add"; layer: DesignLayer }
  | { type: "move"; id: string; x: number; y: number }
  | { type: "resize"; id: string; width: number; height: number }
  | { type: "rotate"; id: string; rotation: number }
  | { type: "update"; id: string; values: Partial<Pick<DesignLayer, "text" | "fill" | "fontFamily">> }
  | { type: "delete"; id: string }
  | { type: "duplicate"; id: string; newId: string }
  | { type: "reorder"; id: string; direction: "front" | "back" | "forward" | "backward" }
  | { type: "select"; id: string | null }
  | { type: "view"; view: string }
  | { type: "variant"; variantId: string | null; colour?: string }
  | { type: "undo" }
  | { type: "redo" };

export function createDesignState(productId: string, views: string[] = ["Front"]): DesignState {
  return {
    version: 1, productId, variantId: null, colour: "", activeView: views[0] ?? "Front",
    selectedLayerId: null,
    views: Object.fromEntries((views.length ? views : ["Front"]).map(view => [view, { layers: [] }])),
    history: [], future: [],
  };
}

function core(state: DesignState): DesignCore {
  return structuredClone({
    version: state.version,
    productId: state.productId,
    variantId: state.variantId,
    colour: state.colour,
    activeView: state.activeView,
    selectedLayerId: state.selectedLayerId,
    views: state.views,
  });
}

function clampLayer(layer: DesignLayer): DesignLayer {
  const width = Math.min(1, Math.max(0.01, layer.width));
  const height = Math.min(1, Math.max(0.01, layer.height));
  return { ...layer, width, height, x: Math.min(1 - width, Math.max(0, layer.x)), y: Math.min(1 - height, Math.max(0, layer.y)) };
}

function updateLayer(state: DesignState, id: string, change: (layer: DesignLayer) => DesignLayer): DesignState {
  const surface = state.views[state.activeView] ?? { layers: [] };
  return { ...state, views: { ...state.views, [state.activeView]: { layers: surface.layers.map(layer => layer.id === id ? clampLayer(change(layer)) : layer) } } };
}

function commit(state: DesignState, change: (draft: DesignState) => DesignState): DesignState {
  const previous = core(state);
  const changed = change(state);
  return { ...changed, history: [...state.history, previous].slice(-50), future: [] };
}

export function designReducer(state: DesignState, action: DesignAction): DesignState {
  if (action.type === "hydrate") return { ...action.design, history: [], future: [] };
  if (action.type === "undo") {
    const previous = state.history.at(-1);
    return previous ? { ...previous, history: state.history.slice(0, -1), future: [core(state), ...state.future] } : state;
  }
  if (action.type === "redo") {
    const next = state.future[0];
    return next ? { ...next, history: [...state.history, core(state)], future: state.future.slice(1) } : state;
  }
  if (action.type === "select") return { ...state, selectedLayerId: action.id };
  if (action.type === "view") {
    return { ...state, activeView: action.view, selectedLayerId: null, views: state.views[action.view] ? state.views : { ...state.views, [action.view]: { layers: [] } } };
  }
  if (action.type === "variant") return { ...state, variantId: action.variantId, colour: action.colour ?? state.colour };
  return commit(state, draft => {
    const surface = draft.views[draft.activeView] ?? { layers: [] };
    if (action.type === "add") return { ...draft, selectedLayerId: action.layer.id, views: { ...draft.views, [draft.activeView]: { layers: [...surface.layers, clampLayer(action.layer)] } } };
    if (action.type === "move") return updateLayer(draft, action.id, layer => ({ ...layer, x: action.x, y: action.y }));
    if (action.type === "resize") return updateLayer(draft, action.id, layer => ({ ...layer, width: action.width, height: action.height }));
    if (action.type === "rotate") return updateLayer(draft, action.id, layer => ({ ...layer, rotation: action.rotation }));
    if (action.type === "update") return updateLayer(draft, action.id, layer => ({ ...layer, ...action.values }));
    if (action.type === "delete") return { ...draft, selectedLayerId: draft.selectedLayerId === action.id ? null : draft.selectedLayerId, views: { ...draft.views, [draft.activeView]: { layers: surface.layers.filter(layer => layer.id !== action.id) } } };
    if (action.type === "duplicate") {
      const source = surface.layers.find(layer => layer.id === action.id);
      if (!source) return draft;
      return { ...draft, selectedLayerId: action.newId, views: { ...draft.views, [draft.activeView]: { layers: [...surface.layers, clampLayer({ ...source, id: action.newId, x: source.x + .03, y: source.y + .03 })] } } };
    }
    if (action.type === "reorder") {
      const layers = [...surface.layers];
      const index = layers.findIndex(layer => layer.id === action.id);
      if (index < 0) return draft;
      const [layer] = layers.splice(index, 1);
      const target = action.direction === "front" ? layers.length : action.direction === "back" ? 0 : action.direction === "forward" ? Math.min(layers.length, index + 1) : Math.max(0, index - 1);
      layers.splice(target, 0, layer);
      return { ...draft, views: { ...draft.views, [draft.activeView]: { layers } } };
    }
    return draft;
  });
}

export function serializeDesign(state: DesignState): DesignCore {
  return core(state);
}
