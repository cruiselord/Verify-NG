"use client";

import { useState, FormEvent } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/lib/auth";
import {
  Building2, Mail, Lock, CheckCircle, Copy, Check,
  ArrowRight, ArrowLeft, Shield, Sparkles, ChevronRight,
  Loader2,
} from "lucide-react";

const USE_CASES = [
  { value: "kyc-onboarding", label: "Customer KYC onboarding" },
  { value: "kyb-verification", label: "Business/KYB verification" },
  { value: "loan-verification", label: "Loan applicant verification" },
  { value: "agent-verification", label: "Agent/field staff verification" },
  { value: "compliance-audit", label: "Compliance audit trail" },
  { value: "other", label: "Other" },
];

const REFERRAL_SOURCES = [
  { value: "search", label: "Google / Search engine" },
  { value: "linkedin", label: "LinkedIn / Social media" },
  { value: "referral", label: "Referral from a colleague" },
  { value: "conference", label: "Conference / Event" },
  { value: "blog", label: "Blog / Article" },
  { value: "other", label: "Other" },
];

const COMPANY_SIZES = [
  { value: "1-10", label: "1–10 employees" },
  { value: "11-50", label: "11–50 employees" },
  { value: "51-200", label: "51–200 employees" },
  { value: "201-1000", label: "201–1,000 employees" },
  { value: "1000+", label: "1,000+ employees" },
];

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-243f.up.railway.app";

export default function SignupPage() {
  const [step, setStep] = useState(0);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [useCase, setUseCase] = useState("");
  const [referralSource, setReferralSource] = useState("");
  const [companySize, setCompanySize] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState<{ email: string; rawKey: string } | null>(null);
  const [copied, setCopied] = useState(false);
  const { loginWithEmail, setApiKey } = useAuth();
  const router = useRouter();

  const handleSignup = async () => {
    setError("");
    setLoading(true);
    try {
      const result = await fetch(`${API_BASE}/auth/signup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email, password, company_name: companyName,
          display_name: companyName || email.split("@")[0],
          use_case: useCase, referral_source: referralSource, company_size: companySize,
        }),
      });
      if (!result.ok) {
        const err = await result.json().catch(() => ({}));
        throw new Error(err.error?.message || err.detail?.error?.message || "Signup failed");
      }

      const data = await result.json();
      if (data.api_key?.raw_key) {
        setApiKey(data.api_key.raw_key);
      }

      if (data.user) {
        const loginRes = await fetch(`${API_BASE}/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, password }),
        });
        if (loginRes.ok) {
          const loginData = await loginRes.json();
          await loginWithEmail(loginData.access_token);
        }
      }

      setSuccess({ email: data.user?.email || email, rawKey: data.api_key?.raw_key || "" });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Signup failed");
    } finally {
      setLoading(false);
    }
  };

  const copyKey = async () => {
    if (success?.rawKey) {
      await navigator.clipboard.writeText(success.rawKey);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const canProceed = () => {
    if (step === 0) return email && password.length >= 8 && companyName;
    if (step === 1) return useCase && referralSource;
    return true;
  };

  if (success) {
    return (
      <div className="min-h-screen bg-[#f8f9fc] flex items-center justify-center p-4">
        <motion.div
          initial={{ opacity: 0, scale: 0.96, y: 12 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          className="w-full max-w-md bg-white rounded-[24px] shadow-lg border border-gray-100 p-8 text-center"
        >
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            transition={{ type: "spring", stiffness: 300, damping: 15, delay: 0.1 }}
            className="w-16 h-16 mx-auto rounded-2xl bg-[#0f172a]/5 flex items-center justify-center mb-5"
          >
            <CheckCircle className="w-8 h-8 text-[#0f172a]" />
          </motion.div>

          <h1 className="text-2xl font-bold tracking-tight mb-1">Account Created</h1>
          <p className="text-sm text-gray-500 mb-6">Welcome to VerifyNG, {success.email}</p>

          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="bg-amber-50 border border-amber-200 rounded-2xl p-5 mb-6 text-left"
          >
            <div className="flex items-center gap-2 mb-3">
              <KeyIcon />
              <p className="text-sm font-semibold text-amber-800">Your API Key</p>
            </div>
            <code className="block bg-white border border-amber-200 rounded-xl px-3 py-2.5 text-xs font-mono break-all select-all mb-3">
              {success.rawKey}
            </code>
            <button
              onClick={copyKey}
              className="w-full py-2 bg-white border border-amber-200 rounded-xl text-xs font-medium hover:bg-amber-50 transition-colors flex items-center justify-center gap-1.5"
            >
              {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? "Copied" : "Copy Key"}
            </button>
            <p className="text-xs text-amber-700 mt-2">Save this now — it will only be shown once.</p>
          </motion.div>

          <motion.button
            whileHover={{ scale: 1.01 }}
            whileTap={{ scale: 0.99 }}
            onClick={() => router.push("/dashboard/overview")}
            className="w-full py-3 bg-[#0f172a] text-white rounded-xl font-medium text-sm hover:bg-[#1e293b] transition-colors flex items-center justify-center gap-2"
          >
            Go to Dashboard
            <ArrowRight className="w-4 h-4" />
          </motion.button>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#f8f9fc] flex items-center justify-center p-4">
      <motion.div
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        <div className="text-center mb-8">
          <div className="w-12 h-12 mx-auto rounded-2xl bg-[#0f172a] flex items-center justify-center mb-4">
            <Shield className="w-6 h-6 text-white" />
          </div>
          <h1 className="text-2xl font-bold tracking-tight">Create Account</h1>
          <p className="text-sm text-gray-500 mt-1">Set up your VerifyNG workspace</p>
        </div>

        <div className="flex items-center justify-center gap-2 mb-8">
          {[0, 1].map((s) => (
            <div key={s} className="flex items-center gap-2">
              <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-medium transition-colors ${
                step === s ? "bg-[#0f172a] text-white" : step > s ? "bg-green-100 text-green-700" : "bg-gray-100 text-gray-400"
              }`}>
                {step > s ? <Check className="w-3.5 h-3.5" /> : s + 1}
              </div>
              {s < 1 && <div className={`w-8 h-px ${step > s ? "bg-green-200" : "bg-gray-200"}`} />}
            </div>
          ))}
        </div>

        <div className="bg-white rounded-[24px] shadow-lg border border-gray-100 p-7">
          <AnimatePresence mode="wait">
            {step === 0 && (
              <motion.div
                key="step0"
                initial={{ opacity: 0, x: -12 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 12 }}
                className="space-y-4"
              >
                <h2 className="font-semibold text-sm mb-4">Company Details</h2>

                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1.5">Company Name</label>
                  <div className="relative">
                    <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                    <input
                      type="text"
                      value={companyName}
                      onChange={(e) => setCompanyName(e.target.value)}
                      placeholder="Your Company Ltd"
                      className="w-full pl-9 pr-3 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#0f172a]/20 focus:border-[#0f172a] transition-shadow"
                    />
                  </div>
                </div>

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
                      placeholder="At least 8 characters"
                      className="w-full pl-9 pr-3 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#0f172a]/20 focus:border-[#0f172a] transition-shadow"
                      required
                      minLength={8}
                    />
                  </div>
                  {password.length > 0 && password.length < 8 && (
                    <p className="text-xs text-red-500 mt-1">Must be at least 8 characters</p>
                  )}
                </div>
              </motion.div>
            )}

            {step === 1 && (
              <motion.div
                key="step1"
                initial={{ opacity: 0, x: -12 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 12 }}
                className="space-y-4"
              >
                <h2 className="font-semibold text-sm mb-4">Tell Us About Your Needs</h2>

                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1.5">What will you use VerifyNG for?</label>
                  <select
                    value={useCase}
                    onChange={(e) => setUseCase(e.target.value)}
                    className="w-full px-3 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#0f172a]/20 focus:border-[#0f172a] transition-shadow"
                  >
                    <option value="">Select a use case...</option>
                    {USE_CASES.map((uc) => (
                      <option key={uc.value} value={uc.value}>{uc.label}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1.5">Company size</label>
                  <select
                    value={companySize}
                    onChange={(e) => setCompanySize(e.target.value)}
                    className="w-full px-3 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#0f172a]/20 focus:border-[#0f172a] transition-shadow"
                  >
                    <option value="">Select company size...</option>
                    {COMPANY_SIZES.map((cs) => (
                      <option key={cs.value} value={cs.value}>{cs.label}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1.5">How did you hear about us?</label>
                  <select
                    value={referralSource}
                    onChange={(e) => setReferralSource(e.target.value)}
                    className="w-full px-3 py-2.5 bg-gray-50 border border-gray-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#0f172a]/20 focus:border-[#0f172a] transition-shadow"
                  >
                    <option value="">Select a source...</option>
                    {REFERRAL_SOURCES.map((rs) => (
                      <option key={rs.value} value={rs.value}>{rs.label}</option>
                    ))}
                  </select>
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          {error && (
            <motion.p
              initial={{ opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
              className="text-sm text-red-600 mt-4"
            >
              {error}
            </motion.p>
          )}

          <div className="flex gap-3 mt-6">
            {step > 0 && (
              <button
                onClick={() => setStep(step - 1)}
                className="flex-1 py-2.5 px-4 bg-gray-100 rounded-xl text-sm font-medium hover:bg-gray-200 transition-colors flex items-center justify-center gap-1.5"
              >
                <ArrowLeft className="w-4 h-4" />
                Back
              </button>
            )}
            {step < 1 ? (
              <button
                onClick={() => setStep(step + 1)}
                disabled={!canProceed()}
                className="flex-1 py-2.5 px-4 bg-[#0f172a] text-white rounded-xl text-sm font-medium disabled:opacity-40 hover:bg-[#1e293b] transition-colors flex items-center justify-center gap-1.5"
              >
                Next
                <ChevronRight className="w-4 h-4" />
              </button>
            ) : (
              <button
                onClick={handleSignup}
                disabled={loading || !canProceed()}
                className="flex-1 py-2.5 px-4 bg-[#0f172a] text-white rounded-xl text-sm font-medium disabled:opacity-40 hover:bg-[#1e293b] transition-colors flex items-center justify-center gap-2"
              >
                {loading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Sparkles className="w-4 h-4" />
                )}
                {loading ? "Creating Account..." : "Create Account"}
              </button>
            )}
          </div>
        </div>

        <p className="mt-6 text-xs text-gray-400 text-center">
          Already have an account?{" "}
          <Link href="/login" className="text-[#0f172a] font-medium hover:underline">Sign in</Link>
        </p>
      </motion.div>
    </div>
  );
}

function KeyIcon() {
  return (
    <svg className="w-4 h-4 text-amber-700" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.778zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4" />
    </svg>
  );
}
