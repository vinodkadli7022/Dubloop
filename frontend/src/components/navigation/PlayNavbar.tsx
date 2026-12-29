"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Compass, FlaskConical, LayoutDashboard, Play, Trophy, User } from "lucide-react";
import { DubLoopLogo } from "@/components/ui/BrandMark";
import { useSessionStore } from "@/stores/session-store";
import { cn } from "@/utils/cn";

const NAV_ITEMS = [
  { href: "/play", label: "Feed", icon: Play },
  { href: "/discover", label: "Discover", icon: Compass },
  { href: "/engine", label: "AI Engine", icon: FlaskConical },
  { href: "/leaderboard", label: "Leaderboard", icon: Trophy },
  { href: "/profile", label: "Profile", icon: User },
];

export function PlayNavbar() {
  const pathname = usePathname();
  const user = useSessionStore((s) => s.user);

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-[#242B31]/90 bg-[#0B0D0E]/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <DubLoopLogo href="/" subtitle="PLAY" />

          <nav className="hidden md:flex items-center gap-1" aria-label="Main navigation">
            {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
              const active = pathname === href || pathname.startsWith(`${href}/`);
              return (
                <Link
                  key={href}
                  href={href}
                  className={cn(
                    "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors",
                    active
                      ? "bg-[#181D22] text-[#C8FF3E]"
                      : "text-[#98A3AD] hover:text-[#F2F5F7] hover:bg-[#14191D]",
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
              href="/studio"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-lg border border-[#2C353D] bg-[#121619] px-3 py-1.5 text-xs font-medium text-[#F2F5F7] hover:border-[#C8FF3E]/50 hover:text-[#C8FF3E] transition-colors"
            >
              <LayoutDashboard className="h-3.5 w-3.5" />
              Studio
            </Link>
            {user ? (
              <Link
                href="/profile"
                className="rounded-lg bg-[#181D22] border border-[#2C353D] px-3 py-1.5 text-xs font-medium text-[#F2F5F7] hover:border-[#C8FF3E]/40 max-w-[140px] truncate"
              >
                {user.display_name}
              </Link>
            ) : (
              <Link
                href="/auth/login"
                className="rounded-lg bg-[#C8FF3E] px-3.5 py-1.5 text-xs font-semibold text-[#0B0D0E] hover:bg-[#D5FF66] transition-colors"
              >
                Sign in
              </Link>
            )}
          </div>
        </div>
      </header>

      {/* Mobile bottom tab bar lives outside header so backdrop-filter never traps fixed positioning */}
      <nav
        className="fixed inset-x-0 bottom-0 z-40 flex md:hidden items-center justify-around border-t border-[#242B31] bg-[#0B0D0E]/95 backdrop-blur-md px-1 pt-1.5 pb-[max(0.5rem,env(safe-area-inset-bottom))]"
        aria-label="Mobile navigation"
      >
        {NAV_ITEMS.filter((item) => item.href !== "/leaderboard").map(({ href, label, icon: Icon }) => {
          const active = pathname === href || pathname.startsWith(`${href}/`);
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex min-h-[44px] min-w-[56px] flex-col items-center justify-center gap-1 rounded-lg px-2 py-1 text-[11px] font-medium",
                active ? "text-[#C8FF3E]" : "text-[#A8B3BD]",
              )}
            >
              <Icon className="h-4 w-4" />
              {label === "AI Engine" ? "Engine" : label}
            </Link>
          );
        })}
        <Link
          href="/studio"
          className={cn(
            "flex min-h-[44px] min-w-[56px] flex-col items-center justify-center gap-1 rounded-lg px-2 py-1 text-[11px] font-medium",
            pathname.startsWith("/studio") ? "text-[#C8FF3E]" : "text-[#A8B3BD]",
          )}
        >
          <LayoutDashboard className="h-4 w-4" />
          Studio
        </Link>
      </nav>
    </>
  );
}
