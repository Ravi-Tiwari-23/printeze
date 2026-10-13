import type { ImageCrop } from "./types";

const localPhotos = new Set(["cap", "catalog-sheet-core", "catalog-sheet-specialty", "flyer", "id-card", "magazine", "mug-detail", "mug-lifestyle", "mug", "shirt-detail", "shirt-lifestyle", "shirt"]);
export function productImageSource(src: string): {src:string;unoptimized:boolean} {
  const name = /^\/images\/products\/([a-z-]+)\.png$/.exec(src)?.[1];
  // These repository photographs are compressed ahead of time. Keep uploaded
  // and remote catalogue photographs on Next's normal responsive optimizer.
  return name && localPhotos.has(name) ? {src:`/images/products/optimized/${name}.webp`,unoptimized:true} : {src,unoptimized:false};
}

// The existing generated catalogue sheets have uneven row heights. Their
// original uniform grid metadata otherwise includes part of the next product.
export function resolveProductCrop(src: string | undefined, crop: ImageCrop | undefined): ImageCrop | undefined {
  const boundaries = src === "/images/products/catalog-sheet-core.png" ? [0, 298 / 1254, 628 / 1254, 912 / 1254, 1]
    : src === "/images/products/catalog-sheet-specialty.png" ? [0, 360 / 1086, 705 / 1086, 1] : null;
  if (!crop || !boundaries || Math.abs(crop.width - .25) > .00001 || Math.abs(crop.height - 1 / (boundaries.length - 1)) > .00001) return crop;
  const row = Math.round(crop.y * (boundaries.length - 1));
  if (row < 0 || row >= boundaries.length - 1) return crop;
  return { ...crop, y: boundaries[row], height: boundaries[row + 1] - boundaries[row] };
}
