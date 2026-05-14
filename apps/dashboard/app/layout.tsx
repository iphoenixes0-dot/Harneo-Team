import type { Metadata } from "next";
import { Space_Mono, Rajdhani } from "next/font/google";
import "./globals.css";

const spaceMono = Space_Mono({
  subsets: ["latin"],
  weight: ["400", "700"],
  variable: "--font-mono",
});

const rajdhani = Rajdhani({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700"],
  variable: "--font-display",
});

export const metadata: Metadata = {
  title: "HARNEO NEXUS PRIME",
  description: "Autonomous B2B Brokerage Operating System",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${spaceMono.variable} ${rajdhani.variable}`}>
      <body>{children}</body>
    </html>
  );
}
