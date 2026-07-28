"use client";

import { createClient } from "@supabase/supabase-js";

function getSupabaseUrl(): string {
  if (typeof window === "undefined") return "";
  return process.env.NEXT_PUBLIC_SUPABASE_URL || "";
}

function getSupabaseAnonKey(): string {
  if (typeof window === "undefined") return "";
  return process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || "";
}

let _supabase: ReturnType<typeof createClient> | null = null;

function getSupabaseClient() {
  if (_supabase) return _supabase;
  const url = getSupabaseUrl();
  const key = getSupabaseAnonKey();
  if (!url || !key) return null;
  _supabase = createClient(url, key);
  return _supabase;
}

export async function signUp(email: string, password: string, companyName?: string) {
  const res = await fetch(
    `${process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-243f.up.railway.app"}/auth/signup`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password, company_name: companyName, display_name: companyName || email.split("@")[0] }),
    }
  );
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: { message: "Signup failed" } }));
    throw new Error(err.error?.message || err.detail?.error?.message || "Signup failed");
  }
  return res.json();
}

export async function signIn(email: string, password: string) {
  const res = await fetch(
    `${process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-243f.up.railway.app"}/auth/login`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    }
  );
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: { message: "Login failed" } }));
    throw new Error(err.error?.message || err.detail?.error?.message || "Invalid credentials");
  }
  return res.json();
}

export async function getMe(token: string) {
  const res = await fetch(
    `${process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-243f.up.railway.app"}/auth/me`,
    {
      headers: { Authorization: `Bearer ${token}` },
    }
  );
  if (!res.ok) throw new Error("Session expired");
  return res.json();
}
