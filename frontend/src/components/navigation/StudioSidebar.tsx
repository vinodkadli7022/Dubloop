"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  Brain,
  FlaskConical,
  LayoutDashboard,
  Library,
  Menu,
  Play,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  X,
} from "lucide-react";
import { DubLoopLogo } from "@/components/ui/BrandMark";
import { useSessionStore } from "@/stores/session-store";
import { cn } from "@/utils/cn";

export const STUDIO_NAV = [
  { href: "/studio", label: "Overview", icon: LayoutDashboard, exact: true },
  { href: "/studio/trends", label: "Trend Intelligence", icon: TrendingUp },
  { href: "/studio/generator", label: "Content Generator", icon: Sparkles },
  { href: "/studio/content", label: "Content Library", icon: Library },
  { href: "/studio/evaluations", label: "AI Evaluations", icon: ShieldCheck },
  { href: "/studio/experiments", label: "Experiments", icon: FlaskConical },
  { href: "/studio/analytics", label: "Player Analytics", icon: BarChart3 },
  { href: "/studio/learning", label: "Learning Engine", icon: Brain },
  { href: "/studio/system", label: "System Health", icon: Activity },
];

export function StudioSidebar() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const { user, logout } = useSessionStore();

  const renderLinks = (onNavigate?: () => void) => (
    <nav className="space-y-1" aria-label="Studio navigation">
      {STUDIO_NAV.map(({ href, label, icon: Icon, exact }) => {
        const active = exact ? pathname === href : pathname.startsWith(href);
        return (
          <Link
            key={href}
            href={href}
            onClick={onNavigate}
            className={cn(
              "flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
              active
                ? "bg-[#C8FF3E]/12 text-[#C8FF3E] border border-[#C8FF3E]/25"
                : "text-[#98A3AD] border border-transparent hover:text-[#F2F5F7] hover:bg-[#181D22]",
            )}
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </Link>
        );
      })}
    </nav>
  );

  return (
    <>
      {/* Mobile top bar */}
      <div className="flex lg:hidden items-center justify-between border-b border-[#242B31] bg-[#121619] px-4 py-3 sticky top-0 z-40">
        <DubLoopLogo href="/studio" subtitle="STUDIO" />
        <button
          onClick={() => setOpen(true)}
          className="rounded-lg border border-[#2C353D] p-2 text-[#F2F5F7]"
          aria-label="Open Studio menu"
        >
          <Menu className="h-5 w-5" />
        </button>
      </div>

      {/* Mobile drawer */}
      {open && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-black/70" onClick={() => setOpen(false)} />
          <aside className="relative flex h-full w-72 flex-col justify-between border-r border-[#242B31] bg-[#121619] p-4">
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <DubLoopLogo href="/studio" subtitle="STUDIO" />
                <button
                  onClick={() => setOpen(false)}
                  className="rounded-lg p-1.5 text-[#98A3AD] hover:text-[#F2F5F7]"
                  aria-label="Close Studio menu"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              {renderLinks(() => setOpen(false))}
            </div>
            <div className="border-t border-[#242B31] pt-3 space-y-2">
              <Link
                href="/play"
                className="flex items-center gap-2 rounded-lg border border-[#2C353D] px-3 py-2 text-xs font-medium text-[#F2F5F7] hover:bg-[#181D22]"
              >
                <Play className="h-3.5 w-3.5 text-[#C8FF3E]" />
                Open DubLoop Play
              </Link>
            </div>
          </aside>
        </div>
      )}

      {/* Desktop fixed rail */}
      <aside className="hidden lg:flex lg:w-64 lg:shrink-0 flex-col justify-between border-r border-[#242B31] bg-[#101417] p-4 sticky top-0 h-screen">
        <div className="space-y-6">
          <div className="px-1 pt-1">
            <DubLoopLogo href="/studio" subtitle="STUDIO" />
          </div>
          {renderLinks()}
        </div>
        <div className="border-t border-[#242B31] pt-4 space-y-3">
          <Link
            href="/play"
            className="flex items-center justify-center gap-2 rounded-lg border border-[#2C353D] bg-[#14191D] px-3 py-2 text-xs font-semibold text-[#F2F5F7] hover:border-[#C8FF3E]/50 hover:text-[#C8FF3E] transition-colors"
          >
            <Play className="h-3.5 w-3.5" />
            Switch to Play Feed
          </Link>
          {user && (
            <div className="flex items-center justify-between gap-2 px-1">
              <div className="min-w-0">
                <p className="truncate text-xs font-medium text-[#F2F5F7]">{user.display_name}</p>
                <p className="truncate font-mono text-[10px] text-[#66717B] uppercase">{user.role}</p>
              </div>
              <button
                onClick={() => void logout()}
                className="text-xs text-[#98A3AD] hover:text-rose-300"
              >
                Sign out
              </button>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}
