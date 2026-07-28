"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Search, ShieldAlert, Lock, Download, FileText,
  Loader2, XCircle, AlertTriangle,
} from "lucide-react";
import { useAuth } from "@/lib/auth";
import { Card } from "@/app/dashboard/components/ui/card";
import { Badge } from "@/app/dashboard/components/ui/badge";

export default function AuditPage() {
  const [auditId, setAuditId] = useState("");
  const [record, setRecord] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const { apiKey, token } = useAuth();
  const effectiveKey = apiKey || (typeof window !== "undefined" ? localStorage.getItem("api_key") : null);
  const effectiveToken = token || (typeof window !== "undefined" ? localStorage.getItem("access_token") : null);
  const authHeader = effectiveKey ? `Bearer ${effectiveKey}` : effectiveToken ? `Bearer ${effectiveToken}` : null;
  const API_BASE = process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-243f.up.railway.app";

  const fetchRecord = async () => {
    if (!auditId.trim()) return;
    setLoading(true);
    setError("");
    setRecord(null);
    try {
      const res = await fetch(`${API_BASE}/audit/${auditId}`, {
        headers: { Authorization: authHeader! },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setRecord(await res.json());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to fetch");
    } finally {
      setLoading(false);
    }
  };

  const downloadPdf = async () => {
    if (!auditId.trim()) return;
    try {
      const res = await fetch(`${API_BASE}/audit/${auditId}/pdf`, {
        headers: { Authorization: authHeader! },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `audit-${auditId}.txt`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Download failed");
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      className="space-y-6 max-w-3xl"
    >
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Audit Records</h1>
        <p className="text-sm text-muted mt-0.5">
          Audit records are <span className="font-medium text-danger">immutable</span>. They cannot be modified or deleted.
        </p>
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

      <Card delay={0} className="!p-4">
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted" />
            <input
              type="text"
              value={auditId}
              onChange={(e) => setAuditId(e.target.value)}
              placeholder="Enter audit record ID (aud_...)"
              className="w-full pl-9 pr-3 py-2.5 bg-gray-50 border border-border rounded-xl text-sm font-mono focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand transition-shadow"
              onKeyDown={(e) => e.key === "Enter" && fetchRecord()}
            />
          </div>
          <motion.button
            whileHover={!loading ? { scale: 1.02 } : {}}
            whileTap={!loading ? { scale: 0.98 } : {}}
            onClick={fetchRecord}
            disabled={loading}
            className="px-5 py-2.5 bg-brand text-white rounded-xl text-sm font-medium hover:bg-brand-hover disabled:opacity-50 transition-colors flex items-center gap-2"
          >
            {loading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Search className="w-4 h-4" />
            )}
            Search
          </motion.button>
        </div>
      </Card>

      <AnimatePresence mode="wait">
        {!record && !loading && !error && (
          <motion.div
            key="empty"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="flex items-center justify-center min-h-[250px]"
          >
            <div className="text-center max-w-sm">
              <div className="w-14 h-14 mx-auto rounded-2xl bg-gray-100 flex items-center justify-center mb-4">
                <ShieldAlert className="w-6 h-6 text-muted" />
              </div>
              <p className="text-sm font-medium text-muted">Enter an audit ID to search</p>
              <p className="text-xs text-muted mt-1">Audit records are created automatically with each verification</p>
            </div>
          </motion.div>
        )}

        {loading && (
          <motion.div
            key="loading"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="flex items-center justify-center min-h-[250px]"
          >
            <div className="text-center">
              <Loader2 className="w-8 h-8 animate-spin text-brand mx-auto mb-3" />
              <p className="text-sm text-muted">Fetching audit record...</p>
            </div>
          </motion.div>
        )}

        {record && !loading && (
          <motion.div
            key="record"
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
          >
            <Card>
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-start gap-3">
                  <div className="p-2 rounded-xl bg-warning/10">
                    <Lock className="w-5 h-5 text-warning" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h2 className="font-semibold text-sm">Audit Record</h2>
                      <Badge variant="warning">Immutable</Badge>
                    </div>
                    <p className="text-xs font-mono text-muted mt-0.5">{record.id as string}</p>
                  </div>
                </div>
                <button
                  onClick={downloadPdf}
                  className="px-3.5 py-2 bg-gray-100 rounded-xl text-xs font-medium hover:bg-gray-200 transition-colors flex items-center gap-1.5"
                >
                  <Download className="w-3.5 h-3.5" />
                  Export
                </button>
              </div>

              <div className="bg-gray-50 rounded-xl p-4 overflow-auto max-h-96">
                <pre className="text-xs font-mono leading-relaxed whitespace-pre-wrap">
                  {JSON.stringify(record, null, 2)}
                </pre>
              </div>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
