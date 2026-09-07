import "./globals.css";

export const metadata = {
  title: "Egreen Quanta · Clinical Workup",
  description:
    "Research prototype. Scores one ECG recording through the measured pipeline. Not a diagnostic device.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-page text-ink antialiased">{children}</body>
    </html>
  );
}
