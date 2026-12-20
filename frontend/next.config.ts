import type { NextConfig } from "next";
const config: NextConfig = { distDir: process.env.INVESTORPULSE_DIST_DIR || ".next", poweredByHeader: false, logging: { incomingRequests: false }, devIndicators: false };
export default config;
