import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/utils/cn";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-lg text-sm font-semibold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3E] focus-visible:ring-offset-2 focus-visible:ring-offset-[#0B0D0E] disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        primary: "bg-[#C8FF3E] text-[#0B0D0E] hover:bg-[#D5FF66]",
        secondary: "bg-[#1A2026] text-[#F2F5F7] border border-[#2C353D] hover:bg-[#232B33]",
        outline: "border border-[#323C45] bg-transparent text-[#F2F5F7] hover:bg-[#181D22]",
        ghost: "bg-transparent text-[#98A3AD] hover:text-[#F2F5F7] hover:bg-[#181D22]",
        danger: "bg-rose-500/15 text-rose-300 border border-rose-500/30 hover:bg-rose-500/25",
      },
      size: {
        sm: "h-8 px-3 text-xs",
        md: "h-10 px-4 text-sm",
        lg: "h-12 px-6 text-base",
        icon: "h-9 w-9",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button ref={ref} className={cn(buttonVariants({ variant, size }), className)} {...props} />
  ),
);
Button.displayName = "Button";

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: React.ReactNode;
  tone?: "lime" | "emerald" | "amber" | "rose" | "cyan" | "neutral";
  className?: string;
}) {
  const tones = {
    lime: "bg-[#C8FF3E]/12 text-[#C8FF3E] border-[#C8FF3E]/30",
    emerald: "bg-emerald-500/12 text-emerald-300 border-emerald-500/30",
    amber: "bg-amber-500/12 text-amber-300 border-amber-500/30",
    rose: "bg-rose-500/12 text-rose-300 border-rose-500/30",
    cyan: "bg-teal-400/12 text-teal-300 border-teal-400/30",
    neutral: "bg-[#1A2026] text-[#98A3AD] border-[#2C353D]",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-md border px-2 py-0.5 font-mono text-[11px] font-medium uppercase tracking-wide",
        tones[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

export function Card({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={cn("rounded-2xl border border-[#242B31] bg-[#121619]", className)}>
      {children}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-lg bg-[#1A2026]", className)} />;
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="rounded-2xl border border-dashed border-[#2C353D] bg-[#121619]/60 p-10 text-center space-y-3">
      <h3 className="font-display text-lg font-semibold text-[#F2F5F7]">{title}</h3>
      <p className="mx-auto max-w-md text-sm text-[#98A3AD]">{description}</p>
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
}

export function ErrorBanner({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
      <span>{message}</span>
      {onRetry && (
        <Button size="sm" variant="danger" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}
