import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  images: {
    // The only images that Next.js may resize.
    localPatterns: [{ pathname: "/photos/**", search: "" }],
  },
  experimental: {
    serverActions: {
      // Photos are uploaded through a Server Action. Same limit as the API: 10 MB plus the form.
      bodySizeLimit: 10 * 1024 * 1024 + 100 * 1024,
    },
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
