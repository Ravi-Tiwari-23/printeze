import type { NextConfig } from "next";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants";

const sharedConfig: NextConfig = {
  skipTrailingSlashRedirect: true,
  images: { remotePatterns: [{ protocol: "https", hostname: "**" }] },
  poweredByHeader: false,
  output: "standalone",
  async headers() {
    return [{ source: "/(.*)", headers: [{ key: "X-Content-Type-Options", value: "nosniff" }, { key: "Referrer-Policy", value: "no-referrer" }, {key:"X-Frame-Options",value:"DENY"}, {key:"Permissions-Policy",value:"camera=(), microphone=(), geolocation=()"}] }];
  },
};

// Keep dev compilation separate from production builds, which may run while
// the local site is open. NEXT_BUILD_DIR still supports isolated QA builds.
export default function nextConfig(phase: string): NextConfig {
  return { ...sharedConfig, distDir: process.env.NEXT_BUILD_DIR ?? (phase === PHASE_DEVELOPMENT_SERVER ? ".next-dev" : ".next") };
}
