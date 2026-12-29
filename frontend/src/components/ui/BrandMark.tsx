import Link from "next/link";
import { cn } from "@/utils/cn";

export function DubLoopMark({ className = "h-7 w-7" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <rect width="36" height="36" rx="9" fill="#181D22" stroke="#2C353D" strokeWidth="1" />
      <circle cx="14.5" cy="18" r="7" stroke="#C8FF3E" strokeWidth="2.8" />
      <circle cx="21.5" cy="18" r="7" stroke="#F2F5F7" strokeWidth="2.4" strokeOpacity="0.92" />
      <circle cx="18" cy="18" r="2.2" fill="#C8FF3E" />
    </svg>
  );
}

export function DubLoopLogo({
  href = "/",
  subtitle,
  className,
}: {
  href?: string;
  subtitle?: string;
  className?: string;
}) {
  return (
    <Link href={href} className={cn("inline-flex items-center gap-2.5 group", className)}>
      <DubLoopMark className="h-7 w-7 transition-transform duration-200 group-hover:scale-105" />
      <div className="leading-none">
        <div className="font-display text-[17px] font-bold tracking-tight text-[#F2F5F7]">
          Dub<span className="text-[#C8FF3E]">Loop</span>
        </div>
        {subtitle && (
          <div className="mt-0.5 font-mono text-[10px] uppercase tracking-[0.14em] text-[#66717B]">
            {subtitle}
          </div>
        )}
      </div>
    </Link>
  );
}
