import type { DesignCore } from "@/components/editor/design-state";
import { authRequest } from "./auth-api";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export type DesignDocument = {
  version: 1;
  product_id: string;
  variant_id: string | null;
  colour: string;
  canvases: Array<{
    view: string;
    layers: Array<{
      id: string;
      kind: "text" | "image";
      print_area_id: string | null;
      x: number;
      y: number;
      width: number;
      height: number;
      rotation: number;
      text?: string;
      asset_id?: string;
      style: { fill?: string; font_family?: string };
    }>;
  }>;
};

export type SavedDesign = {
  id: string;
  name: string;
  product_id: string;
  product_slug: string | null;
  document: DesignDocument;
  version: number;
  updated_at: string;
};

export function toDesignDocument(state: DesignCore): DesignDocument {
  return {
    version: 1,
    product_id: state.productId,
    variant_id: state.variantId,
    colour: state.colour,
    canvases: Object.entries(state.views).map(([view, surface]) => ({
      view,
      layers: surface.layers.map(layer => ({
        id: layer.id,
        kind: layer.kind,
        print_area_id: layer.printAreaId ?? null,
        x: layer.x,
        y: layer.y,
        width: layer.width,
        height: layer.height,
        rotation: layer.rotation,
        ...(layer.text ? { text: layer.text } : {}),
        ...(layer.assetId ? { asset_id: layer.assetId } : {}),
        style: { ...(layer.fill ? { fill: layer.fill } : {}), ...(layer.fontFamily ? { font_family: layer.fontFamily } : {}) },
      })),
    })),
  };
}

export function fromDesignDocument(document: DesignDocument): DesignCore {
  const views = Object.fromEntries(document.canvases.map(canvas => [canvas.view, {
    layers: canvas.layers.map(layer => ({
      id: layer.id,
      kind: layer.kind,
      x: layer.x,
      y: layer.y,
      width: layer.width,
      height: layer.height,
      rotation: layer.rotation,
      text: layer.text,
      printAreaId: layer.print_area_id ?? undefined,
      assetId: layer.asset_id,
      assetUrl: layer.asset_id ? `${apiUrl}/artwork/${encodeURIComponent(layer.asset_id)}` : undefined,
      fill: layer.style.fill,
      fontFamily: layer.style.font_family,
    })),
  }]));
  const activeView = document.canvases[0]?.view ?? "Front";
  return { version: 1, productId: document.product_id, variantId: document.variant_id, colour: document.colour, activeView, selectedLayerId: null, views };
}

export function loadDesign(id: string): Promise<SavedDesign> {
  return authRequest(`/designs/${encodeURIComponent(id)}`);
}

export function listDesigns(): Promise<SavedDesign[]> {
  return authRequest("/designs");
}

export function saveDesign(name: string, state: DesignCore, id?: string, expectedVersion?: number): Promise<SavedDesign> {
  return authRequest(id ? `/designs/${id}` : "/designs", {
    method: id ? "PUT" : "POST",
    body: JSON.stringify({ name, document: toDesignDocument(state), ...(id ? { expected_version: expectedVersion } : {}) }),
  });
}

export function uploadArtwork(file: File): Promise<{ id: string }> {
  const form = new FormData();
  form.append("file", file);
  return authRequest("/artwork", { method: "POST", body: form });
}
