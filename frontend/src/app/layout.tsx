import type { Metadata, Viewport } from "next";

import { AuthProvider } from "@/components/auth-provider";
import { FormLanguageProvider } from "@/components/form-engine/language";
import "./globals.css";

export const metadata: Metadata = {
  title: "Seva Hospital - Case Papers",
  description: "Digital case papers, consent forms and patient media for Seva Hospital.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#b0143c",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-dvh font-sans antialiased">
        <AuthProvider>
          <FormLanguageProvider>{children}</FormLanguageProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
