import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export default function PrivacyPage() {
  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />
      <main className="flex-1 mx-auto max-w-4xl px-4 py-14 sm:px-6">
        <Badge variant="electric" className="mb-3">Privacy &amp; Data Protection</Badge>
        <h1 className="font-[var(--font-display)] text-3xl sm:text-4xl font-extrabold text-[#15213D] mb-8">
          Privacy Policy
        </h1>
        <Card className="space-y-6 text-sm text-[#15213D] leading-relaxed">
          <section>
            <h2 className="font-[var(--font-display)] text-lg font-bold mb-2">1. Private Resume Storage</h2>
            <p className="text-[#747B8B]">
              Uploaded PDF and DOCX resumes are stored outside public web directories under randomized filenames. Only your authenticated account can read, download, re-analyze, or delete your documents.
            </p>
          </section>
          <section>
            <h2 className="font-[var(--font-display)] text-lg font-bold mb-2">2. Fair, Non-Discriminatory Ranking</h2>
            <p className="text-[#747B8B]">
              CareerMatch AI never inspects or ranks candidates using protected personal characteristics (such as gender, race, religion, caste, age, disability, or marital status). Scores rely solely on skills, semantic relevance, experience, role alignment, education, and user-stated preferences.
            </p>
          </section>
          <section>
            <h2 className="font-[var(--font-display)] text-lg font-bold mb-2">3. Public Job Data Provenance</h2>
            <p className="text-[#747B8B]">
              Job listings are fetched exclusively from official public ATS APIs (Greenhouse, Lever, Ashby) and permitted public career pages. Every listing retains its original source URL, official apply URL, and verification timestamp.
            </p>
          </section>
          <section>
            <h2 className="font-[var(--font-display)] text-lg font-bold mb-2">4. Full Account &amp; Data Deletion</h2>
            <p className="text-[#747B8B]">
              You can permanently delete your account, uploaded resume files, extracted profile, match history, saved jobs, and career roadmaps anytime from Dashboard → Profile &amp; Settings.
            </p>
          </section>
        </Card>
      </main>
      <Footer />
    </div>
  );
}
