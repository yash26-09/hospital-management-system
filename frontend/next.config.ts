import type { NextConfig } from "next";

const r2Host = process.env.NEXT_PUBLIC_R2_HOST ?? "*.r2.cloudflarestorage.com";

// Local dev only (set in docker-compose.yml): serve the API on the web app's own
// origin, as Caddy does in production. Unset in production builds.
const apiProxyTarget = process.env.API_PROXY_TARGET;

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // Minimal server bundle for the production Docker stage.
  output: "standalone",
  // Thumbnails come from presigned R2 URLs; next/image resizes them so a gallery
  // never pulls a full-resolution file.
  images: {
    remotePatterns: [{ protocol: "https", hostname: r2Host }],
    minimumCacheTTL: 300,
  },
  async rewrites() {
    if (!apiProxyTarget) return [];
    return [{ source: "/api/:path*", destination: `${apiProxyTarget}/api/:path*` }];
  },
  experimental: {
    optimizePackageImports: ["lucide-react"],
  },
};

export default nextConfig;
