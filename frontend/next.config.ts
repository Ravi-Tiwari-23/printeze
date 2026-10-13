import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Isolate browser QA builds from an already-running local storefront.
  distDir: process.env.NEXT_BUILD_DIR ?? ".next",
  images: { remotePatterns: [{ protocol: "https", hostname: "**" }] },
  async rewrites() { return [{source:"/api/v1/media/:path*",destination:`${(process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1")}/media/:path*`}]; },
  poweredByHeader: false,
  output: "standalone",
  async headers() {
    return [{ source: "/(.*)", headers: [{ key: "X-Content-Type-Options", value: "nosniff" }, { key: "Referrer-Policy", value: "no-referrer" }, {key:"X-Frame-Options",value:"DENY"}, {key:"Permissions-Policy",value:"camera=(), microphone=(), geolocation=()"}] }];
  },
};

export default nextConfig;
