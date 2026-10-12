import { ImageResponse } from "next/og";

export const size = { width: 180, height: 180 };
export const contentType = "image/png";

export default function AppleIcon() {
  return new ImageResponse(<div style={{ alignItems: "center", background: "#F8F7F5", display: "flex", height: "100%", justifyContent: "center", width: "100%" }}><svg height="124" viewBox="0 0 48 48" width="124"><path fill="#102C4B" d="M7 20h34v22H7zM4 14h40v9H4z"/><path fill="#E64E45" d="M21 14h6v28h-6zM24 14C15 14 12 9 14 5c2-4 9-1 10 9Zm0 0c9 0 12-5 10-9-2-4-9-1-10 9Z"/></svg></div>, size);
}
