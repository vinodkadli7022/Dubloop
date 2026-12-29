"use client";

import { create } from "zustand";
import { authService } from "@/services/auth";
import type { UserDTO } from "@/types/api";

interface SessionState {
  user: UserDTO | null;
  checked: boolean;
  setUser: (user: UserDTO | null) => void;
  hydrate: () => Promise<void>;
  logout: () => Promise<void>;
}

export const useSessionStore = create<SessionState>((set) => ({
  user: null,
  checked: false,
  setUser: (user) => set({ user, checked: true }),
  hydrate: async () => {
    try {
      const user = await authService.me();
      set({ user, checked: true });
    } catch {
      set({ user: null, checked: true });
    }
  },
  logout: async () => {
    await authService.logout();
    set({ user: null, checked: true });
  },
}));
