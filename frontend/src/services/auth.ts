import { apiPost } from "@/lib/api/client";
import type { Me } from "@/types/api";

export const signIn = (identifier: string, password: string, code = "") =>
  apiPost<Me>("auth/login/", { identifier, password, code });

export const signOut = () => apiPost<void>("auth/logout/");

export const changePassword = (current_password: string, new_password: string) =>
  apiPost<void>("auth/password/", { current_password, new_password });
