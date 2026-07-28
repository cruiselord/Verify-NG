"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Search, Filter, X, ChevronLeft, ChevronRight,
  CheckCircle, XCircle, AlertTriangle, Loader2,
  Eye, FileText, Shield, Clock,
} from "lucide-react";
import { api, VerificationListItem, VerificationDetail } from "@/lib/api";
import { Card } from "@/app/dashboard/components/ui/card";
import { Badge, StatusDot } from "@/app/dashboard/components/ui/badge";

type StatusFilter = "" | "COMPLETED" | "FAILED" | "FLAGGED";

const FILTER_TABS: { value: StatusFilter; label: string }[] = [
  { value: "", label: "All" },
  { value: "COMPLETED", label: "Completed" },
  { value: "FAILED", label: "Failed" },
  { value: "FLAGGED", label: "Flagged" },
];

function fieldConfidenceColor(conf: number) {
  if (conf >= 0.9) return "text-success";
  if (conf >= 0.7) return "text-warning";
  return "text-danger";
}

export default function VerificationsPage() {
  const [items, setItems] = useState<VerificationListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("");
  const [selected, setSelected] = useState<VerificationDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const fetchVerifications = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = { page: String(page), per_page: "25" };
      if (statusFilter) params.status = statusFilter;
      const result = await api.listVerifications(params);
      setItems(result.items);
      setTotal(result.total);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchVerifications();
  }, [page, statusFilter]);

  const totalPages = Math.ceil(total / 25);

  const openDetail = async (id: string) => {
    setDetailLoading(true);
    try {
      const detail = await api.getVerification(id);
      setSelected(detail);
    } catch {
      // silent
    } finally {
      setDetailLoading(false);
    }
  };

  const statusBadge = (status: string, isAuthentic: boolean | null) => {
    if (status === "COMPLETED" && isAuthentic === false) {
      return <Badge variant="warning">Flagged</Badge>;
    }
    const map: Record<string, { variant: "success" | "danger" | "warning" | "default"; label: string }> = {
      COMPLETED: { variant: "success", label: "Completed" },
      FAILED: { variant: "danger", label: "Failed" },
      FLAGGED: { variant: "warning", label: "Flagged" },
    };
    const m = map[status] || { variant: "default" as const, label: status };
    return <Badge variant={m.variant}>{m.label}</Badge>;
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      className="space-y-6"
    >
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Verifications</h1>
          <p className="text-sm text-muted mt-0.5">{total} total verification{total !== 1 ? "s" : ""}</p>
        </div>
      </div>

      <div className="flex items-center gap-2">
        {FILTER_TABS.map((tab) => (
          <button
            key={tab.value}
            onClick={() => { setStatusFilter(tab.value); setPage(1); }}
            className={`px-3.5 py-2 text-sm font-medium rounded-xl transition-all ${
              statusFilter === tab.value
                ? "bg-brand/10 text-brand"
                : "text-muted hover:text-text hover:bg-gray-100"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="p-4 bg-danger/10 text-danger rounded-xl border border-danger/20 text-sm">{error}</div>
      )}

      <Card delay={0} className="!p-0 overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-6 h-6 animate-spin text-brand" />
          </div>
        ) : items.length === 0 ? (
          <div className="flex items-center justify-center py-16">
            <div className="text-center">
              <div className="w-12 h-12 mx-auto rounded-2xl bg-gray-100 flex items-center justify-center mb-3">
                <Search className="w-5 h-5 text-muted" />
              </div>
              <p className="text-sm font-medium text-muted">No verifications found</p>
              <p className="text-xs text-muted mt-1">
                {statusFilter ? "Try a different filter" : "Upload a document to get started"}
              </p>
            </div>
          </div>
        ) : (
          <div className="divide-y divide-border">
            <div className="hidden sm:grid grid-cols-5 gap-4 px-5 py-3 text-xs font-medium text-muted uppercase tracking-wide bg-gray-50/50">
              <span>ID</span>
              <span>Document</span>
              <span>Status</span>
              <span>Date</span>
              <span>Reference</span>
            </div>
            {items.map((item, i) => (
              <motion.div
                key={item.id}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: i * 0.02 }}
                className="grid grid-cols-1 sm:grid-cols-5 gap-2 sm:gap-4 px-5 py-4 hover:bg-gray-50 cursor-pointer transition-colors"
                onClick={() => openDetail(item.id)}
              >
                <div className="flex items-center gap-2">
                  <StatusDot
                    status={
                      item.status === "COMPLETED" && item.is_authentic !== false
                        ? "authentic"
                        : item.status === "FAILED"
                        ? "failed"
                        : "suspicious"
                    }
                  />
                  <span className="font-mono text-xs">{item.id.slice(0, 16)}...</span>
                </div>
                <div className="flex items-center gap-1.5 text-sm sm:pl-0 pl-7">
                  <FileText className="w-3.5 h-3.5 text-muted" />
                  {item.document_type}
                </div>
                <div className="sm:pl-0 pl-7">{statusBadge(item.status, item.is_authentic)}</div>
                <div className="text-sm text-muted sm:pl-0 pl-7">{new Date(item.created_at).toLocaleDateString()}</div>
                <div className="font-mono text-xs text-muted sm:pl-0 pl-7">{item.reference_id || "—"}</div>
              </motion.div>
            ))}
          </div>
        )}
      </Card>

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-3">
          <button
            disabled={page <= 1}
            onClick={() => setPage(page - 1)}
            className="px-3 py-2 text-sm border border-border rounded-xl hover:bg-gray-50 disabled:opacity-40 disabled:cursor-not-allowed transition-colors flex items-center gap-1"
          >
            <ChevronLeft className="w-3.5 h-3.5" />
            Previous
          </button>
          <span className="text-sm text-muted">Page {page} of {totalPages}</span>
          <button
            disabled={page >= totalPages}
            onClick={() => setPage(page + 1)}
            className="px-3 py-2 text-sm border border-border rounded-xl hover:bg-gray-50 disabled:opacity-40 disabled:cursor-not-allowed transition-colors flex items-center gap-1"
          >
            Next
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      <AnimatePresence>
        {selected && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4"
            onClick={() => setSelected(null)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.96, y: 8 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.96, y: 8 }}
              transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
              className="bg-surface rounded-2xl max-w-2xl w-full max-h-[85vh] overflow-auto shadow-xl border border-border"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-center justify-between p-5 border-b border-border">
                <div className="flex items-center gap-3">
                  <Shield className="w-5 h-5 text-brand" />
                  <h2 className="font-semibold">Verification Detail</h2>
                </div>
                <button
                  onClick={() => setSelected(null)}
                  className="p-1.5 rounded-lg hover:bg-gray-100 text-muted transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              <div className="p-5 space-y-4">
                <div className="flex items-center gap-3">
                  <StatusDot
                    status={
                      selected.status === "COMPLETED" && selected.is_authentic !== false
                        ? "authentic"
                        : selected.status === "FAILED"
                        ? "failed"
                        : "suspicious"
                    }
                  />
                  <div>
                    <p className="text-sm font-medium">{selected.document_type}</p>
                    <p className="text-xs text-muted font-mono">{selected.id}</p>
                  </div>
                  <div className="ml-auto flex items-center gap-2 text-xs text-muted">
                    <Clock className="w-3 h-3" />
                    {selected.processing_time_ms}ms
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="bg-gray-50 rounded-xl p-3">
                    <p className="text-xs text-muted mb-1">Authentic</p>
                    <div className="flex items-center gap-1.5">
                      {selected.is_authentic ? (
                        <CheckCircle className="w-4 h-4 text-success" />
                      ) : (
                        <XCircle className="w-4 h-4 text-danger" />
                      )}
                      <span className="text-sm font-medium">{selected.is_authentic ? "Yes" : "No"}</span>
                    </div>
                    {selected.authentication_score != null && (
                      <div className="mt-2 h-1 bg-gray-200 rounded-full overflow-hidden">
                        <div
                          className="h-full rounded-full bg-brand transition-all"
                          style={{ width: `${selected.authentication_score * 100}%` }}
                        />
                      </div>
                    )}
                  </div>
                  <div className="bg-gray-50 rounded-xl p-3">
                    <p className="text-xs text-muted mb-1">Fraud Risk</p>
                    <p className="text-sm font-medium">
                      {(selected.fraud_check_result?.score || 0) >= 0.8 ? "Low" : "Medium"}
                    </p>
                    <p className="text-xs text-muted mt-1">
                      Score: {((selected.fraud_check_result?.score || 0) * 100).toFixed(0)}%
                    </p>
                  </div>
                </div>

                {selected.extracted_fields && Object.keys(selected.extracted_fields).length > 0 && (
                  <div>
                    <h3 className="text-xs font-medium text-muted uppercase tracking-wide mb-2">Extracted Fields</h3>
                    <div className="space-y-1">
                      {Object.entries(selected.extracted_fields).map(([key, field]) => (
                        <div key={key} className="flex items-center justify-between py-2 px-3 rounded-xl hover:bg-gray-50 transition-colors">
                          <div>
                            <p className="text-[10px] font-medium text-muted uppercase tracking-wide">{key.replace(/_/g, " ")}</p>
                            <p className="text-sm font-medium">{field.value}</p>
                          </div>
                          <span className={`text-xs font-mono font-medium ${fieldConfidenceColor(field.confidence)}`}>
                            {(field.confidence * 100).toFixed(0)}%
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="text-xs text-muted">
                  Created: {new Date(selected.created_at).toLocaleString()}
                </div>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
