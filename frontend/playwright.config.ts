import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  use: { baseURL: process.env.INVESTORPULSE_TEST_URL || "http://localhost:3000", trace: "off", screenshot: "only-on-failure" },
  reporter: "list",
});
