import type { Metadata } from "next";
import { Header, Footer } from "@/components/ui";
import "./globals.css";
export const metadata: Metadata = { title: { default: "InvestorPulse — Your questions, answered and sourced", template: "%s · InvestorPulse" }, description: "Official-source fund facts and Groww support information, connected to product feedback." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><a className="skip-link" href="#main">Skip to content</a><Header /><main id="main">{children}</main><Footer /></body></html>;
}
