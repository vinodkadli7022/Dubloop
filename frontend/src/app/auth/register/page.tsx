"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { DubLoopLogo } from "@/components/ui/BrandMark";
import { Button, Card, ErrorBanner } from "@/components/ui/primitives";
import { authService } from "@/services/auth";
import { useSessionStore } from "@/stores/session-store";

const regSchema = z.object({
  display_name: z.string().min(2, "Display name must be at least 2 characters"),
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

type RegForm = z.infer<typeof regSchema>;

export default function RegisterPage() {
  const router = useRouter();
  const setUser = useSessionStore((s) => s.setUser);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegForm>({ resolver: zodResolver(regSchema) });

  const onSubmit = async (values: RegForm) => {
    setError(null);
    try {
      const res = await authService.register(values.email, values.display_name, values.password);
      setUser(res.user);
      router.push("/play");
    } catch (err) {
      setError((err as Error).message || "Could not create account.");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#0B0D0E] p-4">
      <div className="w-full max-w-md space-y-6">
        <div className="flex justify-center">
          <DubLoopLogo href="/" subtitle="JOIN" />
        </div>
        <Card className="p-6 sm:p-7 space-y-5">
          <div className="space-y-1 text-center">
            <h1 className="font-display text-2xl font-bold">Create Player Account</h1>
            <p className="text-sm text-[#98A3AD]">
              Save bookmarks, earn achievements, and personalize your feed.
            </p>
          </div>
          {error && <ErrorBanner message={error} />}
          <form onSubmit={(e) => void handleSubmit(onSubmit)(e)} className="space-y-4">
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-[#98A3AD]">Display name</label>
              <input
                {...register("display_name")}
                className="w-full rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3.5 py-2.5 text-sm text-[#F2F5F7] focus:border-[#C8FF3E] focus:outline-none"
                placeholder="Ada Lovelace"
              />
              {errors.display_name && <p className="text-xs text-rose-300">{errors.display_name.message}</p>}
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-[#98A3AD]">Email</label>
              <input
                type="email"
                {...register("email")}
                className="w-full rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3.5 py-2.5 text-sm text-[#F2F5F7] focus:border-[#C8FF3E] focus:outline-none"
              />
              {errors.email && <p className="text-xs text-rose-300">{errors.email.message}</p>}
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium text-[#98A3AD]">Password (8+ chars)</label>
              <input
                type="password"
                {...register("password")}
                className="w-full rounded-lg border border-[#2C353D] bg-[#0B0D0E] px-3.5 py-2.5 text-sm text-[#F2F5F7] focus:border-[#C8FF3E] focus:outline-none"
              />
              {errors.password && <p className="text-xs text-rose-300">{errors.password.message}</p>}
            </div>
            <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
              {isSubmitting ? "Creating account..." : "Create Account"}
            </Button>
          </form>
          <p className="text-center text-xs text-[#98A3AD]">
            Already registered?{" "}
            <Link href="/auth/login" className="text-[#C8FF3E] hover:underline">
              Sign in
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}
