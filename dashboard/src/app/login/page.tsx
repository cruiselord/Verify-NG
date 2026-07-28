"use client";

import { useState, FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import { signIn } from "@/lib/supabase";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-243f.up.railway.app";

export default function LoginPage() {
  const [mode, setMode] = useState<"email" | "apikey">("email");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [key, setKey] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { login, loginWithEmail, setApiKey, apiKey } = useAuth();
  const router = useRouter();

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
      router.push("/dashboard/overview");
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
      router.push("/dashboard/overview");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid API key");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="w-full max-w-md p-8 bg-white rounded-lg shadow-md">
        <div className="text-center mb-6">
          <h1 className="text-2xl font-bold">VerifyNG</h1>
          <p className="text-gray-500">KYC Compliance Dashboard</p>
        </div>

        <div className="flex mb-6 bg-gray-100 rounded-lg p-1">
          <button
            onClick={() => setMode("email")}
            className={`flex-1 py-2 text-sm rounded-md font-medium transition-colors ${mode === "email" ? "bg-white shadow-sm text-blue-700" : "text-gray-500 hover:text-gray-700"}`}
          >
            Email & Password
          </button>
          <button
            onClick={() => setMode("apikey")}
            className={`flex-1 py-2 text-sm rounded-md font-medium transition-colors ${mode === "apikey" ? "bg-white shadow-sm text-blue-700" : "text-gray-500 hover:text-gray-700"}`}
          >
            API Key
          </button>
        </div>

        {mode === "email" ? (
          <form onSubmit={handleEmailSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Your password"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                required
              />
            </div>

            {error && <p className="text-red-600 text-sm">{error}</p>}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2 px-4 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 font-medium"
            >
              {loading ? "Signing in..." : "Sign In"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleKeySubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">API Key</label>
              <input
                type="password"
                value={key}
                onChange={(e) => setKey(e.target.value)}
                placeholder="vng_test_..."
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 font-mono text-sm"
                required
              />
            </div>

            {error && <p className="text-red-600 text-sm">{error}</p>}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2 px-4 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 font-medium"
            >
              {loading ? "Verifying..." : "Sign In"}
            </button>
          </form>
        )}

        <div className="mt-4 text-center space-y-2">
          <Link href="/signup" className="text-xs text-blue-600 hover:underline block">
            Don&apos;t have an account? Sign up
          </Link>
          <p className="text-xs text-gray-400">
            API key sign-in uses vng_test_ / vng_live_ keys
          </p>
        </div>
      </div>
    </div>
  );
}
