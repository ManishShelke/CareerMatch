"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Bookmark,
  Briefcase,
  Compass,
  FileText,
  LayoutDashboard,
  LogOut,
  Map,
  Menu,
  Settings,
  Sparkles,
  Target,
  TrendingUp,
  X,
} from "lucide-react";
import { BrandLogo } from "@/components/layout/BrandLogo";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/dialog";
import { useAuth } from "@/hooks/useAuth";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/dashboard/resume", label: "My Resume", icon: FileText },
  { href: "/dashboard/analysis", label: "Resume Analysis", icon: Sparkles },
  { href: "/dashboard/jobs", label: "Find Jobs", icon: Briefcase },
  { href: "/dashboard/recommended", label: "Recommended Jobs", icon: Compass },
  { href: "/dashboard/best-match", label: "Best Career Match", icon: Target },
  { href: "/dashboard/skills-gap", label: "Skills Gap", icon: TrendingUp },
  { href: "/dashboard/roadmap", label: "Career Roadmap", icon: Map },
  { href: "/dashboard/saved", label: "Saved Jobs", icon: Bookmark },
  { href: "/dashboard/settings", label: "Profile & Settings", icon: Settings },
];

const PUBLIC_DASHBOARD_PATHS = new Set(["/dashboard/jobs"]);

export function DashboardShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, logout } = useAuth();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const isPublicBrowse =
    PUBLIC_DASHBOARD_PATHS.has(pathname) || pathname.startsWith("/dashboard/jobs/");

  useEffect(() => {
    if (!loading && !user && !isPublicBrowse) {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [loading, user, isPublicBrowse, pathname, router]);

  const handleLogout = async () => {
    await logout();
    router.push("/");
  };

  if (loading && !isPublicBrowse) {
    return (
      <div className="min-h-screen graph-paper-bg p-6 sm:p-10">
        <div className="mx-auto max-w-6xl space-y-6">
          <Skeleton className="h-16 w-64" />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Skeleton className="h-36" />
            <Skeleton className="h-36" />
            <Skeleton className="h-36" />
          </div>
          <Skeleton className="h-72" />
        </div>
      </div>
    );
  }

  if (!user && !isPublicBrowse) {
    return null;
  }

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="px-5 pt-6 pb-5 border-b border-[#E9E7DD]">
        <BrandLogo href={user ? "/dashboard" : "/"} />
      </div>

      <nav
        aria-label="Dashboard navigation"
        className="flex-1 overflow-y-auto px-3 py-4 space-y-1"
      >
        {NAV_ITEMS.map((item) => {
          const active =
            item.href === "/dashboard"
              ? pathname === "/dashboard"
              : pathname === item.href || pathname.startsWith(`${item.href}/`);
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setDrawerOpen(false)}
              className={cn(
                "flex items-center gap-3 rounded-2xl px-3.5 py-2.5 text-sm font-medium transition-all",
                active
                  ? "bg-[#0047FF] text-white shadow-[0_6px_16px_-6px_rgba(0,71,255,0.5)]"
                  : "text-[#15213D] hover:bg-[#FFF8E7] hover:text-[#0047FF]"
              )}
            >
              <Icon className="h-4.5 w-4.5 shrink-0" />
              <span className="truncate">{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-[#E9E7DD] p-4 space-y-3">
        {user ? (
          <>
            <div className="rounded-2xl bg-[#FFF8E7] border border-[#E9E7DD] px-3.5 py-2.5">
              <p className="text-xs font-bold text-[#15213D] truncate">
                {user.name || user.email.split("@")[0]}
              </p>
              <p className="text-[11px] text-[#747B8B] truncate">{user.email}</p>
            </div>
            <Button
              variant="secondary"
              size="sm"
              className="w-full justify-start"
              onClick={handleLogout}
            >
              <LogOut className="h-4 w-4" />
              Log out
            </Button>
          </>
        ) : (
          <div className="space-y-2">
            <Link href="/login" onClick={() => setDrawerOpen(false)} className="block">
              <Button variant="secondary" size="sm" className="w-full">
                Log in
              </Button>
            </Link>
            <Link href="/register" onClick={() => setDrawerOpen(false)} className="block">
              <Button size="sm" className="w-full">
                Sign up
              </Button>
            </Link>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="min-h-screen graph-paper-bg flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-68 lg:flex-col lg:fixed lg:inset-y-0 border-r border-[#E9E7DD] bg-white z-30">
        {sidebarContent}
      </aside>

      {/* Mobile Top Bar */}
      <div className="lg:hidden fixed top-0 inset-x-0 z-30 flex h-16 items-center justify-between border-b border-[#E9E7DD] bg-white/95 backdrop-blur-sm px-4">
        <BrandLogo href={user ? "/dashboard" : "/"} />
        <button
          type="button"
          onClick={() => setDrawerOpen(true)}
          aria-label="Open navigation menu"
          className="rounded-full border border-[#E9E7DD] bg-[#FFF8E7] p-2 text-[#15213D]"
        >
          <Menu className="h-5 w-5" />
        </button>
      </div>

      {/* Mobile Drawer */}
      {drawerOpen && (
        <div
          className="lg:hidden fixed inset-0 z-50 flex bg-[#15213D]/40"
          onClick={() => setDrawerOpen(false)}
        >
          <aside
            className="relative w-72 max-w-[82vw] h-full bg-white shadow-2xl border-r border-[#E9E7DD]"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              type="button"
              onClick={() => setDrawerOpen(false)}
              aria-label="Close navigation menu"
              className="absolute right-3 top-5 rounded-full border border-[#E9E7DD] p-1.5 text-[#747B8B]"
            >
              <X className="h-4 w-4" />
            </button>
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <main className="flex-1 lg:pl-68 pt-16 lg:pt-0 min-w-0">
        <div className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8 lg:px-10">
          {children}
        </div>
      </main>
    </div>
  );
}
