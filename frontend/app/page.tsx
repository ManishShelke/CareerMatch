import Link from "next/link";
import {
  ArrowRight,
  CheckCircle2,
  Compass,
  FileSearch,
  Globe,
  Map,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { HeroPreview } from "@/components/landing/HeroPreview";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

const FEATURES = [
  {
    icon: FileSearch,
    title: "Structured Resume Extraction",
    desc: "Upload PDF or DOCX resumes. Our hybrid NLP pipeline extracts contact info, skills with evidence, projects, education, and experience—never inventing missing facts.",
  },
  {
    icon: Globe,
    title: "Live Public Job Discovery",
    desc: "Pulls real postings from official Greenhouse, Lever (US & EU), and Ashby public APIs plus robots.txt-respecting JSON-LD career pages with full source attribution.",
  },
  {
    icon: Target,
    title: "Explainable Compatibility",
    desc: "Weighted scoring across required skills (35%), semantic similarity (25%), experience (15%), role alignment (10%), education (5%), and preferences (10%).",
  },
  {
    icon: Sparkles,
    title: "Your Best Career Match",
    desc: "Ranks your top 5 live roles and spotlights #1—or honestly tells you when no role clears our minimum threshold instead of forcing a poor fit.",
  },
  {
    icon: TrendingUp,
    title: "AI Resume Analyzer",
    desc: "Evaluates completeness, skill coverage, readability, and formatting heuristics, explaining why every recommendation was generated.",
  },
  {
    icon: Map,
    title: "30 / 60 / 90-Day Roadmap",
    desc: "Separates skills verified in your resume from market-suggested gaps and builds a practical weekly plan linked to official documentation.",
  },
];

const STEPS = [
  {
    step: "01",
    title: "Upload & Verify Your Profile",
    desc: "Drop your PDF or DOCX resume. Review every extracted skill, project, and preference before confirming.",
  },
  {
    step: "02",
    title: "Discover Real Opportunities",
    desc: "Run live job discovery against verified ATS boards and permitted public career pages—India, Bengaluru, or Remote worldwide.",
  },
  {
    step: "03",
    title: "Match, Compare & Grow",
    desc: "Inspect your explainable score breakdown, apply directly on the employer's official site, and follow your 30/60/90-day skill plan.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />

      <main className="flex-1">
        {/* Hero */}
        <section className="mx-auto max-w-7xl px-4 pt-14 pb-16 sm:px-6 lg:px-8 lg:pt-20 lg:pb-24">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
            <div className="lg:col-span-7 space-y-7">
              <Badge variant="electric" className="px-4 py-1.5 text-xs font-semibold">
                <Compass className="h-3.5 w-3.5" />
                Skill-First · Verified Public Jobs · Explainable AI
              </Badge>

              <h1 className="font-[var(--font-display)] text-4xl sm:text-5xl lg:text-[56px] font-extrabold tracking-tight text-[#15213D] leading-[1.08]">
                Your Resume Has Potential.{" "}
                <span className="text-[#0047FF]">
                  Let&apos;s Find Its Perfect Job.
                </span>
              </h1>

              <p className="max-w-xl text-base sm:text-lg text-[#747B8B] leading-relaxed">
                Upload your resume. Let AI understand your skills, discover real
                opportunities, and find the jobs that match your career goals.
              </p>

              <div className="flex flex-wrap items-center gap-3.5 pt-1">
                <Link href="/register">
                  <Button size="lg">
                    Upload Your Resume
                    <ArrowRight className="h-4.5 w-4.5" />
                  </Button>
                </Link>
                <Link href="/dashboard/jobs">
                  <Button variant="secondary" size="lg">
                    Explore Jobs
                  </Button>
                </Link>
              </div>

              <div className="flex flex-wrap gap-x-6 gap-y-2 pt-2 text-xs font-medium text-[#747B8B]">
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-[#16845B]" />
                  Built for freshers &amp; experienced engineers
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <ShieldCheck className="h-4 w-4 text-[#0047FF]" />
                  Private resume storage &amp; fair ranking
                </span>
              </div>
            </div>

            <div className="lg:col-span-5">
              <HeroPreview />
            </div>
          </div>
        </section>

        {/* Features */}
        <section id="features" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="max-w-2xl mb-10">
            <Badge variant="outline" className="mb-3">Platform Capabilities</Badge>
            <h2 className="font-[var(--font-display)] text-3xl sm:text-4xl font-extrabold tracking-tight text-[#15213D]">
              Built for accuracy, trust, and real job discovery.
            </h2>
            <p className="mt-3 text-[#747B8B]">
              No fabricated listings. No black-box percentages. Every recommendation links back to a real employer source and shows the exact math behind the match.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {FEATURES.map((feat) => {
              const Icon = feat.icon;
              return (
                <div key={feat.title} className="cm-card-interactive p-6 sm:p-7 flex flex-col gap-4">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EEF3FF] text-[#0047FF]">
                    <Icon className="h-6 w-6" />
                  </div>
                  <h3 className="font-[var(--font-display)] text-lg font-bold text-[#15213D]">
                    {feat.title}
                  </h3>
                  <p className="text-sm text-[#747B8B] leading-relaxed">{feat.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* How It Works */}
        <section id="how-it-works" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="cm-card p-8 sm:p-12">
            <div className="max-w-2xl mb-10">
              <Badge variant="cream" className="mb-3">How It Works</Badge>
              <h2 className="font-[var(--font-display)] text-3xl font-extrabold tracking-tight text-[#15213D]">
                From resume upload to verified career match in three clear steps.
              </h2>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
              {STEPS.map((s) => (
                <div key={s.step} className="space-y-3">
                  <span className="inline-flex h-11 w-11 items-center justify-center rounded-2xl bg-[#0047FF] text-white font-[var(--font-display)] font-extrabold text-sm">
                    {s.step}
                  </span>
                  <h3 className="font-[var(--font-display)] text-lg font-bold text-[#15213D]">
                    {s.title}
                  </h3>
                  <p className="text-sm text-[#747B8B] leading-relaxed">{s.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Electric Blue Callout Banner */}
        <section className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
          <div className="cm-electric-card p-8 sm:p-12 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-8">
            <div className="max-w-2xl space-y-3">
              <Badge variant="inverse">Transparent Hybrid AI Matching</Badge>
              <h2 className="font-[var(--font-display)] text-3xl sm:text-4xl font-extrabold tracking-tight text-white">
                Ready to see where your skills fit best?
              </h2>
              <p className="text-white/85 text-base leading-relaxed">
                Runs cleanly with deterministic NLP and local TF-IDF / Sentence Transformer embeddings—and optionally connects to OpenAI-compatible, Anthropic, or Gemini models when you add an API key.
              </p>
            </div>
            <div className="flex flex-wrap gap-3 shrink-0">
              <Link href="/register">
                <Button variant="inverse" size="lg">
                  Get Started Free
                  <ArrowRight className="h-4.5 w-4.5" />
                </Button>
              </Link>
              <Link href="/login">
                <Button variant="outlineInverse" size="lg">
                  Sign In
                </Button>
              </Link>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
