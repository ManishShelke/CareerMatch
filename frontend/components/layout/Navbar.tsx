"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Menu, X } from "lucide-react";
import { BrandLogo } from "@/components/layout/BrandLogo";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";

export function Navbar() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-[#E9E7DD] bg-[#FFF8E7]/95 backdrop-blur-sm">
      <div className="mx-auto flex h-18 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <BrandLogo />

        <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-[#15213D]">
          <Link href="/#features" className="hover:text-[#0047FF] transition-colors">
            Features
          </Link>
          <Link href="/#how-it-works" className="hover:text-[#0047FF] transition-colors">
            How It Works
          </Link>
          <Link href="/dashboard/jobs" className="hover:text-[#0047FF] transition-colors">
            Explore Jobs
          </Link>
          <Link href="/about" className="hover:text-[#0047FF] transition-colors">
            About
          </Link>
        </nav>

        <div className="hidden md:flex items-center gap-3">
          {user ? (
            <Link href="/dashboard">
              <Button size="sm">Open Dashboard</Button>
            </Link>
          ) : (
            <>
              <Link href="/login">
                <Button variant="ghost" size="sm">
                  Log in
                </Button>
              </Link>
              <Link href="/register">
                <Button size="sm">Upload Your Resume</Button>
              </Link>
            </>
          )}
        </div>

        <button
          type="button"
          className="md:hidden rounded-full border border-[#E9E7DD] bg-white p-2 text-[#15213D]"
          onClick={() => setOpen((v) => !v)}
          aria-label="Toggle navigation menu"
          aria-expanded={open}
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <div className="md:hidden border-t border-[#E9E7DD] bg-white px-4 py-4 space-y-3">
          <Link href="/#features" onClick={() => setOpen(false)} className="block py-2 text-sm font-medium text-[#15213D]">
            Features
          </Link>
          <Link href="/#how-it-works" onClick={() => setOpen(false)} className="block py-2 text-sm font-medium text-[#15213D]">
            How It Works
          </Link>
          <Link href="/dashboard/jobs" onClick={() => setOpen(false)} className="block py-2 text-sm font-medium text-[#15213D]">
            Explore Jobs
          </Link>
          <Link href="/about" onClick={() => setOpen(false)} className="block py-2 text-sm font-medium text-[#15213D]">
            About
          </Link>
          <div className="pt-2 flex flex-col gap-2">
            {user ? (
              <Link href="/dashboard" onClick={() => setOpen(false)}>
                <Button className="w-full">Open Dashboard</Button>
              </Link>
            ) : (
              <>
                <Link href="/login" onClick={() => setOpen(false)}>
                  <Button variant="secondary" className="w-full">Log in</Button>
                </Link>
                <Link href="/register" onClick={() => setOpen(false)}>
                  <Button className="w-full">Upload Your Resume</Button>
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
