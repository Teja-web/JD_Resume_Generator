import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async redirects() {
    return [{ source: "/", destination: "/resumes/upload", permanent: false }];
  },
};

export default nextConfig;
