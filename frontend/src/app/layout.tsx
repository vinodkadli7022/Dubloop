import type { Metadata } from "next";
import { Analytics } from "@vercel/analytics/next";
import { Inter, JetBrains_Mono, Plus_Jakarta_Sans } from "next/font/google";
import { AppProviders } from "@/app/providers";
import { SITE_URL } from "@/config/env";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["500", "600", "700", "800"],
  variable: "--font-plus-jakarta",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-jetbrains",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "DubLoop — From Trending Topics to Playable Games",
    template: "%s · DubLoop",
  },
  description:
    "Discover what people care about, generate interactive experiences, verify their quality, and improve content through player feedback. An independent engineering prototype.",
  openGraph: {
    type: "website",
    siteName: "DubLoop",
    title: "DubLoop — From Trending Topics to Playable Games",
    description:
      "Every session makes the next game better. Evidence-grounded AI games evaluated before publication and improved through player feedback.",
    url: "/",
  },
  twitter: {
    card: "summary_large_image",
    title: "DubLoop — From Trending Topics to Playable Games",
    description:
      "Discover emerging topics, play verified mini-games, and inspect the closed-loop AI engine powering them.",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      className={`${inter.variable} ${plusJakarta.variable} ${jetbrainsMono.variable} dark`}
    >
      <body className="min-h-screen bg-[#0B0D0E] text-[#F2F5F7] font-sans antialiased">
        <AppProviders>{children}</AppProviders>
        <Analytics />
      </body>
    </html>
  );
}
