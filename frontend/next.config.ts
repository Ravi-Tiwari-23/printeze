import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Isolate browser QA builds from an already-running local storefront.
  distDir: process.env.NEXT_BUILD_DIR ?? ".next",
  skipTrailingSlashRedirect: true,
  images: { remotePatterns: [{ protocol: "https", hostname: "**" }] },
  poweredByHeader: false,
  output: "standalone",
  async headers() {
    return [{ source: "/(.*)", headers: [{ key: "X-Content-Type-Options", value: "nosniff" }, { key: "Referrer-Policy", value: "no-referrer" }, {key:"X-Frame-Options",value:"DENY"}, {key:"Permissions-Policy",value:"camera=(), microphone=(), geolocation=()"}] }];
  },
};

export default nextConfig;
