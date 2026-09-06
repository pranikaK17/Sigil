import "./globals.css";
import Nav from "@/components/Nav";
import { ArmProvider } from "@/lib/arm";

export const metadata = {
  title: "Egreen Quanta",
  description: "Hybrid quantum-classical platform for early disease detection",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-slate-50 text-slate-900 antialiased">
        <ArmProvider>
          <div className="flex min-h-screen">
            <Nav />
            <main className="flex-1 p-8">
              <div className="mx-auto max-w-5xl">{children}</div>
            </main>
          </div>
        </ArmProvider>
      </body>
    </html>
  );
}
