import type { Metadata, Viewport } from "next";
import { Archivo } from "next/font/google";

import { Providers } from "@/components/providers";
import { themeBootScript } from "@/theme/theme";

import "./globals.css";

const archivo = Archivo({ subsets: ["latin"], axes: ["wdth"], variable: "--font-archivo", display: "swap" });

export const metadata: Metadata = {
  title: { default: "ReCraft Admin", template: "%s · ReCraft Admin" },
  description: "Moderation, disputes, transport and platform settings for ReCraft.",
  robots: { index: false, follow: false },
};

export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning className={archivo.variable}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeBootScript }} />
      </head>
      <body className="min-h-dvh">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
