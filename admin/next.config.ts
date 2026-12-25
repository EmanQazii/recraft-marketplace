import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // A self-contained server bundle for the Docker image (deploy/).
  output: "standalone",
  images: { unoptimized: true },
  poweredByHeader: false,
};

export default nextConfig;
