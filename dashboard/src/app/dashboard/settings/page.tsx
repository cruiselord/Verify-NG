"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Key, Copy, Check, Plus, X, AlertTriangle, CheckCircle,
  Trash2, Users, Building2, Globe, Shield, ExternalLink,
  Loader2, Eye, EyeOff, User, XCircle,
} from "lucide-react";
import { api, MeResponse } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Card } from "@/app/dashboard/components/ui/card";
import { Badge } from "@/app/dashboard/components/ui/badge";

export default function SettingsPage() {
  const [keyName, setKeyName] = useState("");
  const [environment, setEnvironment] = useState<"live" | "test">("test");
  const [newKey, setNewKey] = useState<{ raw_key: string; key_id: string; environment: string } | null>(null);
  const [loading, setLoading] = useState(false);
  const [revokeLoading, setRevokeLoading] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const [showNewKey, setShowNewKey] = useState(false);
  const [profile, setProfile] = useState<MeResponse | null>(null);
  const { token, apiKey } = useAuth();

  useEffect(() => {
    if (token) {
      api.getMe(token).then(setProfile).catch(() => {});
    } else if (apiKey) {
      api.getUsage().then((u) => {
        setProfile({
          user: { id: "", email: "" },
          customer: {
            id: "", company_name: "", email: "",
            plan_id: u.plan, monthly_quota: u.monthly_quota,
            current_month_usage: u.used, display_name: "", created_at: "",
          },
          team_members: [],
          api_keys: [{ id: "1", key_prefix: apiKey.slice(0, 15) + "...", name: "Current Key", environment: apiKey.startsWith("vng_live") ? "live" : "test", is_active: true, created_at: "" }],
          current_month_usage: u.used,
        });
      }).catch(() => {});
    }
  }, [token, apiKey]);

  const createKey = async () => {
    if (!apiKey) return;
    setLoading(true);
    setError("");
    setNewKey(null);
    try {
      const result = await api.createApiKey({ name: keyName || `${environment === "live" ? "Live" : "Test"} Key`, environment }, apiKey);
      setNewKey(result);
      setShowNewKey(true);
      setKeyName("");
      if (token) {
        const p = await api.getMe(token);
        setProfile(p);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create key");
    } finally {
      setLoading(false);
    }
  };

  const revokeKey = async (keyId: string) => {
    if (!apiKey) return;
    if (!confirm("Revoke this API key? This cannot be undone.")) return;
    setRevokeLoading(keyId);
    setError("");
    try {
      await api.revokeApiKey(keyId, apiKey);
      if (token) {
        const p = await api.getMe(token);
        setProfile(p);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to revoke key");
    } finally {
      setRevokeLoading(null);
    }
  };

  const copyToClipboard = async () => {
    if (newKey) {
      await navigator.clipboard.writeText(newKey.raw_key);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const usagePct = profile?.customer
    ? Math.round((profile.current_month_usage / profile.customer.monthly_quota) * 100)
    : 0;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      className="space-y-6 max-w-3xl"
    >
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-sm text-muted mt-0.5">Manage your account and API keys</p>
      </div>

      {error && (
        <motion.div
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          className="p-4 bg-danger/10 text-danger rounded-xl border border-danger/20 text-sm flex items-start gap-3"
        >
          <XCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <span>{error}</span>
        </motion.div>
      )}

      <AnimatePresence>
        {newKey && showNewKey && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            className="p-5 bg-warning/10 border border-warning/20 rounded-2xl"
          >
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-warning flex-shrink-0 mt-0.5" />
              <div className="flex-1">
                <p className="text-sm font-medium text-warning mb-2">Save this key — it will only be shown once!</p>
                <div className="flex gap-2">
                  <code className="flex-1 bg-white border border-warning/30 rounded-xl px-3 py-2.5 text-xs font-mono break-all select-all">
                    {newKey.raw_key}
                  </code>
                  <button
                    onClick={copyToClipboard}
                    className="px-3 py-2 bg-white border border-warning/30 rounded-xl text-xs font-medium hover:bg-gray-50 shrink-0 flex items-center gap-1.5 transition-colors"
                  >
                    {copied ? <Check className="w-3.5 h-3.5 text-success" /> : <Copy className="w-3.5 h-3.5" />}
                    {copied ? "Copied" : "Copy"}
                  </button>
                  <button
                    onClick={() => setShowNewKey(false)}
                    className="p-2 text-muted hover:text-text transition-colors"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
                <p className="text-xs text-muted mt-2">Environment: <Badge variant={newKey.environment === "live" ? "success" : "default"}>{newKey.environment}</Badge> &middot; ID: <code className="font-mono">{newKey.key_id}</code></p>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <Card delay={0}>
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 rounded-xl bg-brand/10">
            <Key className="w-4 h-4 text-brand" />
          </div>
          <h2 className="font-semibold text-sm">Create API Key</h2>
        </div>
        <div className="flex gap-2">
          <input
            type="text"
            value={keyName}
            onChange={(e) => setKeyName(e.target.value)}
            placeholder="Key name (e.g. Production App)"
            className="flex-1 px-3 py-2.5 bg-gray-50 border border-border rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand transition-shadow"
          />
          <select
            value={environment}
            onChange={(e) => setEnvironment(e.target.value as "live" | "test")}
            className="px-3 py-2.5 bg-gray-50 border border-border rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand transition-shadow"
          >
            <option value="test">Test</option>
            <option value="live">Live</option>
          </select>
          <motion.button
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            onClick={createKey}
            disabled={loading}
            className="px-5 py-2.5 bg-brand text-white rounded-xl text-sm font-medium hover:bg-brand-hover disabled:opacity-50 transition-colors flex items-center gap-2 shrink-0"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
            Create Key
          </motion.button>
        </div>
      </Card>

      {profile?.api_keys && profile.api_keys.length > 0 && (
        <Card delay={0.05}>
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-info/10">
                <Key className="w-4 h-4 text-info" />
              </div>
              <h2 className="font-semibold text-sm">API Keys ({profile.api_keys.length})</h2>
            </div>
          </div>
          <div className="space-y-1">
            {profile.api_keys.map((key, i) => (
              <motion.div
                key={key.id}
                initial={{ opacity: 0, x: -8 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.03 }}
                className="flex items-center justify-between py-3 px-3 rounded-xl hover:bg-gray-50 transition-colors"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <div className={`p-1.5 rounded-lg ${key.environment === "live" ? "bg-success/10" : "bg-gray-100"}`}>
                    <Shield className={`w-3.5 h-3.5 ${key.environment === "live" ? "text-success" : "text-muted"}`} />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-medium">{key.name || "Unnamed Key"}</p>
                    <div className="flex items-center gap-2 text-xs text-muted mt-0.5">
                      <code className="font-mono bg-gray-100 px-1.5 py-0.5 rounded">{key.key_prefix}</code>
                      <Badge variant={key.environment === "live" ? "success" : "default"}>{key.environment}</Badge>
                      <span className={`${key.is_active ? "text-success" : "text-danger"}`}>
                        {key.is_active ? "Active" : "Revoked"}
                      </span>
                    </div>
                  </div>
                </div>
                {key.is_active && (
                  <button
                    onClick={() => revokeKey(key.id)}
                    disabled={revokeLoading === key.id}
                    className="p-2 rounded-lg text-muted hover:bg-danger/10 hover:text-danger transition-colors disabled:opacity-50"
                  >
                    {revokeLoading === key.id ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Trash2 className="w-4 h-4" />
                    )}
                  </button>
                )}
              </motion.div>
            ))}
          </div>
        </Card>
      )}

      {profile?.customer && (
        <>
          <Card delay={0.1}>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 rounded-xl bg-success/10">
                <Building2 className="w-4 h-4 text-success" />
              </div>
              <h2 className="font-semibold text-sm">Profile</h2>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="bg-gray-50 rounded-xl p-3">
                <div className="flex items-center gap-1.5 text-[10px] font-medium text-muted uppercase tracking-wide mb-1">
                  <User className="w-3 h-3" />
                  Company
                </div>
                <p className="text-sm font-medium">{profile.customer.company_name || "—"}</p>
              </div>
              <div className="bg-gray-50 rounded-xl p-3">
                <div className="flex items-center gap-1.5 text-[10px] font-medium text-muted uppercase tracking-wide mb-1">
                  <Globe className="w-3 h-3" />
                  Email
                </div>
                <p className="text-sm font-medium break-all">{profile.customer.email || profile.user.email}</p>
              </div>
              <div className="bg-gray-50 rounded-xl p-3">
                <div className="flex items-center gap-1.5 text-[10px] font-medium text-muted uppercase tracking-wide mb-1">
                  <Shield className="w-3 h-3" />
                  Plan
                </div>
                <p className="text-sm font-medium capitalize">{profile.customer.plan_id}</p>
              </div>
              <div className="bg-gray-50 rounded-xl p-3">
                <div className="flex items-center gap-1.5 text-[10px] font-medium text-muted uppercase tracking-wide mb-1">
                  <BarChartIcon />
                  Usage
                </div>
                <p className="text-sm font-medium">
                  {profile.current_month_usage} / {profile.customer.monthly_quota}
                </p>
                <div className="mt-2 h-1.5 bg-gray-200 rounded-full overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${Math.min(usagePct, 100)}%` }}
                    transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
                    className={`h-full rounded-full ${usagePct > 90 ? "bg-danger" : usagePct > 70 ? "bg-warning" : "bg-success"}`}
                  />
                </div>
              </div>
            </div>
          </Card>

          <Card delay={0.15}>
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 rounded-xl bg-info/10">
                <Users className="w-4 h-4 text-info" />
              </div>
              <h2 className="font-semibold text-sm">Team Members ({profile.team_members.length})</h2>
            </div>
            {profile.team_members.length === 0 ? (
              <p className="text-sm text-muted py-3 text-center">No team members added yet</p>
            ) : (
              <div className="space-y-1">
                {profile.team_members.map((m) => (
                  <div key={m.id} className="flex items-center justify-between py-2.5 px-3 rounded-xl hover:bg-gray-50 transition-colors">
                    <div>
                      <p className="text-sm font-medium">{m.display_name || m.email}</p>
                      <p className="text-xs text-muted">{m.email}</p>
                    </div>
                    <Badge variant={m.role === "admin" ? "brand" : m.role === "member" ? "info" : "default"}>
                      {m.role}
                    </Badge>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </>
      )}

      <Card delay={0.2}>
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 rounded-xl bg-gray-100">
            <ExternalLink className="w-4 h-4 text-muted" />
          </div>
          <h2 className="font-semibold text-sm">API Base URL</h2>
        </div>
        <code className="text-sm bg-gray-50 border border-border px-3 py-2.5 rounded-xl block break-all font-mono">
          {process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-f345.up.railway.app"}
        </code>
      </Card>
    </motion.div>
  );
}

function BarChartIcon() {
  return (
    <svg className="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <rect x="3" y="14" width="4" height="7" rx="1" />
      <rect x="10" y="9" width="4" height="12" rx="1" />
      <rect x="17" y="4" width="4" height="17" rx="1" />
    </svg>
  );
}
