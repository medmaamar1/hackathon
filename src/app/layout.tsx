import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Sidebar from "@/components/layout/Sidebar";
import Header from "@/components/layout/Header";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Horizon Banking | AI-Powered Financial Inclusion",
  description: "A premium platform helping everyone understand banking rules and manage money efficiently.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <div className="app-container">
          <Sidebar />
          <div className="main-wrapper">
            <Header />
            <main className="content-area">
              {children}
            </main>
          </div>
        </div>

        <style dangerouslySetInnerHTML={{ __html: `
          .app-container {
            display: flex;
            min-height: 100vh;
            background: var(--bg-primary);
          }
          .main-wrapper {
            flex: 1;
            display: flex;
            flex-direction: column;
            min-width: 0;
          }
          .content-area {
            flex: 1;
            padding: 40px;
            margin-left: 0; /* Handled by Sidebar width on wrapper or padding */
          }
          @media (max-width: 1024px) {
            .content-area {
              padding: 20px;
            }
          }
        `}} />
      </body>
    </html>
  );
}
