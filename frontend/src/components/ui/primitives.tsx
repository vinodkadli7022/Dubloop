"use client";

import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/utils/cn";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-xl text-sm font-semibold transition-all duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C8FF3D] focus-visible:ring-offset-2 focus-visible:ring-offset-[#0B0D12] disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        primary: "bg-[#C8FF3D] text-[#0B0D12] hover:bg-[#D7FF6B]",
        secondary: "bg-[#1C202B] text-[#F8FAFC] border border-[#2A3040] hover:bg-[#242938] hover:border-[#374056]",
        outline: "border border-[#374056] bg-transparent text-[#F8FAFC] hover:bg-[#1C202B]",
        ghost: "bg-transparent text-[#AAB2C5] hover:text-[#F8FAFC] hover:bg-[#1C202B]",
        danger: "bg-[#FF647C]/15 text-[#FF8A9D] border border-[#FF647C]/35 hover:bg-[#FF647C]/25",
      },
      size: {
        sm: "h-9 px-3.5 text-xs",
        md: "h-10 px-4 text-sm",
        lg: "h-12 px-6 text-base",
        icon: "h-10 w-10",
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
  tone?: "lime" | "emerald" | "amber" | "rose" | "cyan" | "violet" | "neutral";
  className?: string;
}) {
  const tones = {
    lime: "bg-[#C8FF3D]/12 text-[#C8FF3D] border-[#C8FF3D]/30",
    emerald: "bg-[#2DE2B6]/12 text-[#2DE2B6] border-[#2DE2B6]/30",
    cyan: "bg-[#2DE2B6]/12 text-[#2DE2B6] border-[#2DE2B6]/30",
    violet: "bg-[#8975FF]/15 text-[#C4B5FD] border-[#8975FF]/35",
    amber: "bg-[#FFB454]/12 text-[#FFB454] border-[#FFB454]/30",
    rose: "bg-[#FF647C]/12 text-[#FF8A9D] border-[#FF647C]/35",
    neutral: "bg-[#1C202B] text-[#AAB2C5] border-[#2A3040]",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium tracking-wide",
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
    <div className={cn("rounded-2xl border border-[#2A3040] bg-[#151923]", className)}>
      {children}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-xl bg-[#1C202B]", className)} />;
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
    <div className="rounded-2xl border border-dashed border-[#2A3040] bg-[#151923]/70 p-10 text-center space-y-3">
      <h3 className="font-display text-lg font-semibold text-[#F8FAFC]">{title}</h3>
      <p className="mx-auto max-w-md text-sm text-[#AAB2C5]">{description}</p>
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
    <div
      role="alert"
      className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#FF647C]/35 bg-[#FF647C]/10 px-4 py-3 text-sm text-[#FFB3C0]"
    >
      <span>{message}</span>
      {onRetry && (
        <Button size="sm" variant="danger" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}
