import type { Metadata } from "next";
import "./globals.css";
import SidebarNav from "@/components/SidebarNav";

export const metadata: Metadata = {
  title: "SkylineIQ — Aviation intelligence, in motion",
  description: "Operational aviation intelligence for live airspace, airport and airline teams.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className="h-full antialiased dark"
    >
      <body className="h-full bg-[#0B0F17] text-slate-100 flex overflow-hidden">
        {/* Sidebar Nav Component */}
        <SidebarNav />
        
        {/* Main Content Area */}
        <main className="flex-1 flex flex-col min-w-0 overflow-y-auto relative bg-[#0B0F17] pb-16 md:pb-0">
          {children}
        </main>
      </body>
    </html>
  );
}
