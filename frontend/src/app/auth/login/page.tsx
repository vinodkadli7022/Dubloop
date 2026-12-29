"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { DubLoopLogo } from "@/components/ui/BrandMark";
import { Button, Card, ErrorBanner } from "@/components/ui/primitives";
import { studioService } from "@/services/analytics";
import { authService } from "@/services/auth";
import { useSessionStore } from "@/stores/session-store";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

type LoginForm = z.infer<typeof loginSchema>;

export default function LoginPage() {
  const router = useRouter();
  const setUser = useSessionStore((s) => s.setUser);
  const [error, setError] = useState<string | null>(null);
  const [showDevHelpers, setShowDevHelpers] = useState(false);

  useEffect(() => {
    let active = true;
    studioService
      .getLiveStatus()
      .then((st) => {
        if (active && st.environment !== "production") {
          setShowDevHelpers(true);
        }
      })
      .catch(() => {
        // Stay conservative: keep dev helpers hidden if status check fails.
      });
    return () => {
      active = false;
    };
  }, []);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values: LoginForm) => {
    setError(null);
    try {
      const res = await authService.login(values.email, values.password);
      setUser(res.user);
      router.push(res.user.role === "operator" ? "/studio" : "/play");
    } catch (err) {
      setError((err as Error).message || "Invalid email or password.");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0B0D0E] p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="flex justify-center">
          <DubLoopLogo href="/" subtitle="ACCESS" />
        </div>

        <Card className="p-6 sm:p-7 space-y-5">
          <div className="space-y-1 text-center">
            <h1 className="font-display text-2xl font-bold">Sign in to DubLoop</h1>
            <p className="text-sm text-[#98A3AD]">
              Players save progress; operators unlock DubLoop Studio.
            </p>
          </div>

          {error && <ErrorBanner message={error} />}

          <form onSubmit={(e) => void handleSubmit(onSubmit)(e)} className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-[#98A3AD]">Email</label>
              <input
                type="email"
                {...register("email")}
                className="w-full rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3.5 py-2.5 text-sm text-[#F2F5F7] focus:border-[#C8FF3E] focus:outline-none"
                placeholder="operator@dubloop.dev"
              />
              {errors.email && <p className="text-xs text-rose-300">{errors.email.message}</p>}
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-medium text-[#98A3AD]">Password</label>
              <input
                type="password"
                {...register("password")}
                className="w-full rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3.5 py-2.5 text-sm text-[#F2F5F7] focus:border-[#C8FF3E] focus:outline-none"
              />
              {errors.password && <p className="text-xs text-rose-300">{errors.password.message}</p>}
            </div>

            <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
              {isSubmitting ? "Signing in..." : "Sign in"}
            </Button>
          </form>

          {showDevHelpers && (
            <div className="rounded-xl border border-[#242B31] bg-[#161B20] p-3.5 space-y-2 text-xs text-[#98A3AD]">
              <p className="font-mono text-[10px] uppercase tracking-wider text-[#C8FF3E]">
                Local Seeded Accounts (Dev/Demo Only)
              </p>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setValue("email", "operator@dubloop.dev");
                    setValue("password", "DubLoopOperator!2026");
                  }}
                  className="rounded border border-[#2C353D] bg-[#121619] px-2.5 py-1 hover:border-[#C8FF3E]/50 text-[#F2F5F7]"
                >
                  Fill Operator
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setValue("email", "player@dubloop.dev");
                    setValue("password", "DubLoopPlayer!2026");
                  }}
                  className="rounded border border-[#2C353D] bg-[#121619] px-2.5 py-1 hover:border-[#C8FF3E]/50 text-[#F2F5F7]"
                >
                  Fill Player
                </button>
              </div>
            </div>
          )}

          <p className="text-center text-xs text-[#98A3AD]">
            No account yet?{" "}
            <Link href="/auth/register" className="text-[#C8FF3E] hover:underline">
              Create player account
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}
