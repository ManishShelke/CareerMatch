import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export default function AboutPage() {
  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />
      <main className="flex-1 mx-auto max-w-4xl px-4 py-14 sm:px-6">
        <Badge variant="outline" className="mb-3">About CareerMatch AI</Badge>
        <h1 className="font-[var(--font-display)] text-3xl sm:text-4xl font-extrabold text-[#15213D] mb-8">
          Transparent career matching built around real data.
        </h1>
        <Card className="space-y-5 text-sm text-[#747B8B] leading-relaxed">
          <p>
            CareerMatch AI helps students, freshers, and experienced professionals turn their real resume into a structured, editable skills profile—then matches it against verified live job opportunities from official employer career systems.
          </p>
          <p>
            Unlike generic demo boards or opaque ATS claims, CareerMatch AI clearly separates extracted resume facts from AI suggestions, refuses to fabricate jobs when external sources fail, and treats compatibility scores as transparent heuristics rather than hiring probability predictions.
          </p>
          <div className="pt-4 border-t border-[#E9E7DD] grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="rounded-2xl bg-[#FFF8E7] p-4 border border-[#E9E7DD]">
              <h3 className="font-[var(--font-display)] font-bold text-[#15213D] mb-1">Core Architecture</h3>
              <p className="text-xs">Next.js App Router, FastAPI, SQLAlchemy, PostgreSQL/pgvector (with SQLite local fallback), hybrid NLP &amp; embedding similarity.</p>
            </div>
            <div className="rounded-2xl bg-[#FFF8E7] p-4 border border-[#E9E7DD]">
              <h3 className="font-[var(--font-display)] font-bold text-[#15213D] mb-1">Responsible Discovery</h3>
              <p className="text-xs">Respects robots.txt, enforces SSRF protections, never bypasses CAPTCHAs or logins, and links directly to official application portals.</p>
            </div>
          </div>
        </Card>
      </main>
      <Footer />
    </div>
  );
}
