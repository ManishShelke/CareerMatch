import Link from "next/link";
import { BrandLogo } from "@/components/layout/BrandLogo";

export function Footer() {
  return (
    <footer className="mt-20 border-t border-[#E9E7DD] bg-white">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-8 md:flex-row md:items-center md:justify-between">
          <div>
            <BrandLogo />
            <p className="mt-3 max-w-md text-sm text-[#747B8B] leading-relaxed">
              Explainable resume intelligence, live public job discovery, and skill-first
              career roadmaps built for students, freshers, and experienced professionals.
            </p>
          </div>
          <div className="flex flex-wrap gap-x-8 gap-y-3 text-sm font-medium text-[#15213D]">
            <Link href="/about" className="hover:text-[#0047FF]">About</Link>
            <Link href="/privacy" className="hover:text-[#0047FF]">Privacy Policy</Link>
            <Link href="/contact" className="hover:text-[#0047FF]">Contact</Link>
            <Link href="/dashboard/jobs" className="hover:text-[#0047FF]">Explore Jobs</Link>
          </div>
        </div>
        <div className="mt-8 border-t border-[#E9E7DD] pt-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-xs text-[#747B8B]">
          <p>© {new Date().getFullYear()} CareerMatch AI. Transparent matching with verified public job sources.</p>
          <p>Protected attributes are never used for ranking or recommendations.</p>
        </div>
      </div>
    </footer>
  );
}
