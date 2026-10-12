import { ImageResponse } from "next/og";

export const alt = "Printezy.shop — Your ideas, our prints";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(<div style={{ alignItems: "center", background: "#F8F7F5", color: "#102C4B", display: "flex", height: "100%", justifyContent: "center", padding: "72px", width: "100%" }}><div style={{ alignItems: "center", display: "flex", gap: "42px" }}><svg height="180" viewBox="0 0 48 48" width="180"><path fill="#102C4B" d="M7 20h34v22H7zM4 14h40v9H4z"/><path fill="#E64E45" d="M21 14h6v28h-6zM24 14C15 14 12 9 14 5c2-4 9-1 10 9Zm0 0c9 0 12-5 10-9-2-4-9-1-10 9Z"/></svg><div style={{ display: "flex", flexDirection: "column" }}><span style={{ fontSize: 72, fontWeight: 800 }}>Printezy<span style={{ color: "#E64E45", fontSize: 42 }}>.shop</span></span><span style={{ fontSize: 38, marginTop: 18 }}>Your ideas. Our prints.</span></div></div></div>, size);
}
