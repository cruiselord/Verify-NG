"use client";

import { useState, FormEvent, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { signIn } from "@/lib/supabase";
import { Shield, Mail, Lock, KeyRound, CheckCircle, Loader2 } from "lucide-react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-243f.up.railway.app";

export default function LoginPage() {
  const [mode, setMode] = useState<"email" | "apikey">("email");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [key, setKey] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const { login, loginWithEmail, setApiKey, apiKey } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => {
        setToast(null);
        router.push("/dashboard/overview");
      }, 2000);
      return () => clearTimeout(t);
    }
  }, [toast, router]);

  const handleEmailSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const result = await signIn(email, password);
      await loginWithEmail(result.access_token);
      if (!apiKey && !localStorage.getItem("api_key")) {
        try {
          const provRes = await fetch(`${API_BASE}/auth/provision-key`, {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
              Authorization: `Bearer ${result.access_token}`,
            },
          });
          if (provRes.ok) {
            const keyData = await provRes.json();
            setApiKey(keyData.raw_key);
          }
        } catch {
          // key provisioning is optional
        }
      }
      setToast("Signed in successfully");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoading(false);
    }
  };

  const handleKeySubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(key.trim());
      setToast("Signed in with API key");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid API key");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#f8f9fc] flex items-center justify-center p-4 relative">
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: -16, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -16, scale: 0.96 }}
            className="fixed top-6 left-1/2 -translate-x-1/2 z-50 bg-[#0f172a] text-white px-5 py-3 rounded-2xl shadow-lg flex items-center gap-2.5 text-sm"
          >
            <CheckCircle className="w-4 h-4 text-green-400" />
            {toast}
          </motion.div>
        )}
      </AnimatePresence>

      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        <div className="text-center mb-8">
          <div className="w-12 h-12 mx-auto rounded-2xl bg-[#0f172a] flex items-center justify-center mb-4">
            <Shield className="w-6 h-6 text-white" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight">Welcome back</h1>
          <p className="text-sm text-gray-500 mt-1">Sign in to your VerifyNG account</p>
        </div>

        <div className="flex mb-6 bg-gray-100 rounded-xl p-1">
          <button
            onClick={() => setMode("email")}
            className={`flex-1 py-2 text-sm rounded-lg font-medium transition-all ${
              mode === "email" ? "bg-white shadow-sm text-[#0f172a]" : "text-gray-500 hover:text-gray-700"
            }`}
          >
            Email & Password
          </button>
          <button
            onClick={() => setMode("apikey")}
            className={`flex-1 py-2 text-sm rounded-lg font-medium transition-all ${
              mode === "apikey" ? "bg-white shadow-sm text-[#0f172a]" : "text-gray-500 hover:text-gray-700"
            }`}
          >
            API Key
          </button>
        </div>

        <div className="bg-white rounded-[24px] shadow-lg border border-gray-100 p-7">
          {mode === "email" ? (
            <form onSubmit={handleEmailSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1.5">Email</label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@company.com"
                    className="w-full pl-9 pr-3 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#0f172a]/20 focus:border-[#0f172a] transition-shadow"
                    required
                  />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1.5">Password</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Your password"
                    className="w-full pl-9 pr-3 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#0f172a]/20 focus:border-[#0f172a] transition-shadow"
                    required
                  />
                </div>
              </div>

              <AnimatePresence>
                {error && (
                  <motion.p
                    initial={{ opacity: 0, y: -4 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }}
                    className="text-sm text-red-600"
                  >
                    {error}
                  </motion.p>
                )}
              </AnimatePresence>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 px-4 bg-[#0f172a] text-white rounded-xl font-medium text-sm hover:bg-[#1e293b] disabled:opacity-50 transition-colors flex items-center justify-center gap-2"
              >
                {loading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Mail className="w-4 h-4" />
                )}
                {loading ? "Signing in..." : "Sign In"}
              </button>
            </form>
          ) : (
            <form onSubmit={handleKeySubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1.5">API Key</label>
                <div className="relative">
                  <KeyRound className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="password"
                    value={key}
                    onChange={(e) => setKey(e.target.value)}
                    placeholder="vng_test_..."
                    className="w-full pl-9 pr-3 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm font-mono focus:outline-none focus:ring-2 focus:ring-[#0f172a]/20 focus:border-[#0f172a] transition-shadow"
                    required
                  />
                </div>
              </div>

              <AnimatePresence>
                {error && (
                  <motion.p
                    initial={{ opacity: 0, y: -4 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }}
                    className="text-sm text-red-600"
                  >
                    {error}
                  </motion.p>
                )}
              </AnimatePresence>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 px-4 bg-[#0f172a] text-white rounded-xl font-medium text-sm hover:bg-[#1e293b] disabled:opacity-50 transition-colors flex items-center justify-center gap-2"
              >
                {loading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <KeyRound className="w-4 h-4" />
                )}
                {loading ? "Verifying..." : "Sign In"}
              </button>
            </form>
          )}
        </div>

        <div className="mt-6 text-center space-y-2">
          <Link href="/signup" className="text-xs text-[#0f172a] font-medium hover:underline block">
            Don&apos;t have an account? Sign up
          </Link>
          <p className="text-xs text-gray-400">
            API keys start with <span className="font-mono">vng_test_</span> or <span className="font-mono">vng_live_</span>
          </p>
        </div>
      </motion.div>
    </div>
  );
}
