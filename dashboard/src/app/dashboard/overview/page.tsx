"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  FileCheck, AlertTriangle, Clock, Shield,
  Activity, ChevronRight, BarChart3, Users,
} from "lucide-react";
import { api, UsageStats, MeResponse, VerificationListItem } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { KPI, Card, SummaryCard } from "@/app/dashboard/components/ui/card";
import { Badge, StatusDot } from "@/app/dashboard/components/ui/badge";

export default function OverviewPage() {
  const [usage, setUsage] = useState<UsageStats | null>(null);
  const [profile, setProfile] = useState<MeResponse | null>(null);
  const [recentV, setRecentV] = useState<VerificationListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const { token, apiKey } = useAuth();

  useEffect(() => {
    const load = async () => {
      try {
        const [u, p, v] = await Promise.all([
          api.getUsage().catch(() => null),
          token ? api.getMe(token).catch(() => null) : Promise.resolve(null),
          api.listVerifications({ page: "1", per_page: "5" }).catch(() => ({ items: [], total: 0 })),
        ]);
        setUsage(u);
        setProfile(p);
        setRecentV(v.items);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Failed to load");
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [token]);

  const usagePercent = usage ? Math.round((usage.used / usage.monthly_quota) * 100) : 0;

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 w-48 bg-gray-200 rounded-lg animate-pulse" />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-28 bg-gray-200 rounded-[16px] animate-pulse" />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="h-64 bg-gray-200 rounded-[16px] animate-pulse" />
          <div className="h-64 bg-gray-200 rounded-[16px] animate-pulse" />
        </div>
      </div>
    );
  }

  const completed = recentV.filter((v) => v.status === "COMPLETED").length;
  const flagged = recentV.filter((v) => v.is_authentic === false).length;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      className="space-y-6"
    >
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Overview</h1>
          {profile?.customer && (
            <p className="text-sm text-muted mt-0.5">{profile.customer.company_name}</p>
          )}
        </div>
        <Badge variant="success">
          <span className="flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-success animate-pulse" />
            API Online
          </span>
        </Badge>
      </div>

      {error && (
        <div className="p-4 bg-danger/10 text-danger rounded-xl border border-danger/20 text-sm">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <KPI
          label="Verifications (30d)"
          value={usage?.used.toLocaleString() || "0"}
          trend={{ direction: "up", pct: "18%" }}
          icon={<FileCheck className="w-4 h-4" />}
          color="brand"
          delay={0}
        />
        <KPI
          label="Fraud Flags"
          value={flagged.toString()}
          trend={{ direction: "down", pct: "12%" }}
          icon={<AlertTriangle className="w-4 h-4" />}
          color="danger"
          delay={0.05}
        />
        <KPI
          label="Avg Processing"
          value="1.8s"
          icon={<Clock className="w-4 h-4" />}
          color="success"
          delay={0.1}
        />
        <KPI
          label="Success Rate"
          value={recentV.length > 0 ? `${Math.round((completed / recentV.length) * 100)}%` : "—"}
          icon={<Activity className="w-4 h-4" />}
          color="info"
          delay={0.15}
        />
        <KPI
          label="Compliance Score"
          value="97%"
          icon={<Shield className="w-4 h-4" />}
          color="success"
          delay={0.2}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <Card>
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-sm">Recent Verifications</h2>
              <span className="text-xs text-muted">{recentV.length} latest</span>
            </div>

            {recentV.length === 0 ? (
              <div className="py-8 text-center">
                <BarChart3 className="w-8 h-8 text-gray-300 mx-auto mb-2" />
                <p className="text-sm text-muted">No verifications yet</p>
                <p className="text-xs text-muted mt-1">Upload a document to get started</p>
              </div>
            ) : (
              <div className="space-y-1">
                {recentV.map((v, i) => (
                  <motion.div
                    key={v.id}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.04 }}
                    className="flex items-center justify-between px-3 py-2.5 rounded-xl hover:bg-gray-50 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <StatusDot status={v.is_authentic === false ? "suspicious" : "authentic"} />
                      <div>
                        <p className="text-sm font-medium">{v.document_type}</p>
                        <p className="text-xs text-muted font-mono">{v.id.slice(0, 16)}...</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <Badge variant={v.is_authentic === false ? "danger" : "success"}>
                        {v.is_authentic === false ? "Flagged" : v.status}
                      </Badge>
                      <span className="text-xs text-muted">
                        {new Date(v.created_at).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}
                      </span>
                      <ChevronRight className="w-3.5 h-3.5 text-muted" />
                    </div>
                  </motion.div>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-sm">API Usage</h2>
              {usage && (
                <span className="text-xs text-muted">
                  Resets {new Date(usage.reset_date).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}
                </span>
              )}
            </div>
            {usage && (
              <div className="space-y-3">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-muted">{usage.used.toLocaleString()} of {usage.monthly_quota.toLocaleString()} used</span>
                  <span className="font-semibold">{usagePercent}%</span>
                </div>
                <div className="h-3 bg-gray-100 rounded-full overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }}
                    animate={{ width: `${Math.min(usagePercent, 100)}%` }}
                    transition={{ duration: 0.8, ease: [0.16, 1, 0.3, 1] }}
                    className={`h-full rounded-full ${usagePercent > 80 ? "bg-danger" : usagePercent > 60 ? "bg-warning" : "bg-brand"}`}
                  />
                </div>
                <p className="text-xs text-muted">{usage.remaining.toLocaleString()} verifications remaining</p>
              </div>
            )}
          </Card>
        </div>

        <div className="space-y-4">
          <SummaryCard
            label="Today's Verifications"
            value={recentV.length.toString()}
            sub="past 24 hours"
            delay={0.25}
          />
          <SummaryCard
            label="Plan"
            value={(usage?.plan || "starter").charAt(0).toUpperCase() + (usage?.plan || "starter").slice(1)}
            sub={`${profile?.team_members?.length || 1} team member${profile?.team_members?.length !== 1 ? "s" : ""}`}
            status="info"
            delay={0.3}
          />
          <SummaryCard
            label="API Keys"
            value={`${profile?.api_keys?.length || (apiKey ? 1 : 0)} Active`}
            status="success"
            delay={0.35}
          />

          <Card delay={0.4}>
            <h2 className="font-semibold text-sm mb-3">Document Types</h2>
            <div className="space-y-1.5">
              {[
                { name: "NIN", status: "Stable", color: "success" as const },
                { name: "Passport", status: "Stable", color: "success" as const },
                { name: "Driver's Licence", status: "Stable", color: "success" as const },
                { name: "Others", status: "Experimental", color: "warning" as const },
              ].map((doc) => (
                <div key={doc.name} className="flex items-center justify-between px-3 py-2 rounded-lg bg-gray-50">
                  <span className="text-sm">{doc.name}</span>
                  <Badge variant={doc.color as "success" | "warning"}>{doc.status}</Badge>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </motion.div>
  );
}
