import type { NextConfig } from "next";

const r2Host = process.env.NEXT_PUBLIC_R2_HOST ?? "*.r2.cloudflarestorage.com";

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
  experimental: {
    optimizePackageImports: ["lucide-react"],
  },
};

export default nextConfig;
