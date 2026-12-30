"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Compass, FlaskConical, Play, Trophy, User } from "lucide-react";
import { DubLoopLogo } from "@/components/ui/BrandMark";
import { useSessionStore } from "@/stores/session-store";
import { cn } from "@/utils/cn";

const PRIMARY_NAV = [
  { href: "/play", label: "Play", icon: Play },
  { href: "/discover", label: "Discover", icon: Compass },
  { href: "/leaderboard", label: "Leaderboard", icon: Trophy },
  { href: "/profile", label: "Profile", icon: User },
];

export function PlayNavbar() {
  const pathname = usePathname();
  const user = useSessionStore((s) => s.user);

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-[#2A3040]/80 bg-[#0B0D12]/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
          <DubLoopLogo href="/" subtitle="PLAY" />

          <nav className="hidden md:flex items-center gap-1" aria-label="Main navigation">
            {PRIMARY_NAV.map(({ href, label, icon: Icon }) => {
              const active = pathname === href || pathname.startsWith(`${href}/`);
              return (
                <Link
                  key={href}
                  href={href}
                  className={cn(
                    "inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium transition-colors duration-150",
                    active
                      ? "bg-[#1C202B] text-[#C8FF3D]"
                      : "text-[#AAB2C5] hover:text-[#F8FAFC] hover:bg-[#151923]",
                  )}
                >
                  <Icon className="h-4 w-4" />
                  {label}
                </Link>
              );
            })}
          </nav>

          <div className="flex items-center gap-2.5">
            <Link
              href="/engine"
              className={cn(
                "inline-flex min-h-[38px] items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium transition-colors duration-150",
                pathname.startsWith("/engine")
                  ? "border-[#8975FF]/60 bg-[#8975FF]/15 text-[#C4B5FD]"
                  : "border-[#2A3040] bg-[#151923] text-[#AAB2C5] hover:border-[#8975FF]/50 hover:text-[#F8FAFC]",
              )}
            >
              <FlaskConical className="h-3.5 w-3.5 text-[#8975FF]" />
              <span className="hidden sm:inline">AI Engine</span>
              <span className="sm:hidden">Engine</span>
            </Link>
            {user ? (
              <Link
                href="/profile"
                className="inline-flex min-h-[38px] items-center rounded-xl border border-[#2A3040] bg-[#1C202B] px-3 py-1.5 text-xs font-semibold text-[#F8FAFC] hover:border-[#C8FF3D]/45 max-w-[140px] truncate"
              >
                {user.display_name}
              </Link>
            ) : (
              <Link
                href="/auth/login"
                className="inline-flex min-h-[38px] items-center rounded-xl bg-[#C8FF3D] px-3.5 py-1.5 text-xs font-semibold text-[#0B0D12] hover:bg-[#D7FF6B] transition-colors"
              >
                Sign in
              </Link>
            )}
          </div>
        </div>
      </header>

      {/* Mobile bottom tab bar sits outside <header> so backdrop-filter never traps fixed positioning */}
      <nav
        className="fixed inset-x-0 bottom-0 z-40 flex md:hidden items-center justify-around border-t border-[#2A3040] bg-[#0B0D12]/95 backdrop-blur-md px-1 pt-1.5 pb-[max(0.5rem,env(safe-area-inset-bottom))]"
        aria-label="Mobile navigation"
      >
        {PRIMARY_NAV.map(({ href, label, icon: Icon }) => {
          const active = pathname === href || pathname.startsWith(`${href}/`);
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex min-h-[44px] min-w-[64px] flex-col items-center justify-center gap-1 rounded-xl px-2 py-1 text-[11px] font-medium transition-colors",
                active ? "text-[#C8FF3D]" : "text-[#AAB2C5]",
              )}
            >
              <Icon className="h-4 w-4" />
              {label}
            </Link>
          );
        })}
      </nav>
    </>
  );
}
