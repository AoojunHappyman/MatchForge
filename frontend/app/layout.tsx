import type { Metadata } from "next";
import { Suspense } from "react";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/playfair-display/500.css";
import "@fontsource/ibm-plex-mono/400.css";
import "./globals.css";
import { Providers } from "@/components/providers";
import { Masthead, Footer } from "@/components/layout";
export const metadata: Metadata = {
  title: {
    default: "MatchForge — The Game, Decoded.",
    template: "%s | MatchForge",
  },
  description:
    "Historical football intelligence. Real StatsBomb data, transparent metrics and the beautiful game.",
};
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <Providers>
          <div className="paper">
            <Suspense
              fallback={
                <div className="masthead-placeholder" aria-hidden="true" />
              }
            >
              <Masthead />
            </Suspense>
            <main id="main">
              <Suspense
                fallback={
                  <div className="page-placeholder" role="status">
                    Loading the archive…
                  </div>
                }
              >
                {children}
              </Suspense>
            </main>
            <Footer />
          </div>
        </Providers>
      </body>
    </html>
  );
}
