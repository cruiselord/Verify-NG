"use client";

import { useState, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Upload, Files, X, Shield, FileText, CheckCircle, XCircle,
  Loader2, ArrowRight, AlertTriangle, Layers, FileCheck,
} from "lucide-react";
import { useAuth } from "@/lib/auth";
import { VerificationDetail } from "@/lib/api";
import { Card } from "@/app/dashboard/components/ui/card";
import { Badge, StatusDot } from "@/app/dashboard/components/ui/badge";

const DOC_TYPES = [
  { value: "AUTO", label: "Auto Detect" },
  { value: "NIN", label: "NIN Slip" },
  { value: "PASSPORT", label: "Passport" },
  { value: "DL", label: "Driver's Licence" },
  { value: "VOTERS_CARD", label: "Voter's Card" },
  { value: "BVN_CARD", label: "BVN Card" },
];

const MAX_FILES = 3;
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-243f.up.railway.app";

interface BatchFile {
  file: File;
  preview: string | null;
  idType: string;
}

interface BatchResult {
  index: number;
  status: string;
  result?: VerificationDetail;
  error?: unknown;
}

export default function BatchPage() {
  const [files, setFiles] = useState<BatchFile[]>([]);
  const [results, setResults] = useState<BatchResult[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const { apiKey } = useAuth();

  const addFiles = (newFiles: FileList | File[]) => {
    const remaining = MAX_FILES - files.length;
    const toAdd = Array.from(newFiles).slice(0, remaining);
    const batchFiles: BatchFile[] = toAdd.map((f) => {
      let preview: string | null = null;
      if (f.type.startsWith("image/")) {
        const reader = new FileReader();
        reader.onload = (e) => {
          setFiles((prev) => prev.map((bf) => bf.file === f ? { ...bf, preview: e.target?.result as string } : bf));
        };
        reader.readAsDataURL(f);
      }
      return { file: f, preview, idType: "AUTO" };
    });
    setFiles((prev) => [...prev, ...batchFiles]);
  };

  const removeFile = (index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
    setResults(null);
  };

  const updateIdType = (index: number, idType: string) => {
    setFiles((prev) => prev.map((f, i) => i === index ? { ...f, idType } : f));
  };

  const toBase64 = (f: File): Promise<string> => {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => {
        const result = reader.result as string;
        resolve(result.split(",")[1]);
      };
      reader.onerror = reject;
      reader.readAsDataURL(f);
    });
  };

  const handleSubmit = async () => {
    if (files.length === 0 || !apiKey) return;
    setLoading(true);
    setError("");
    setResults(null);

    try {
      const requests = await Promise.all(
        files.map(async (bf) => {
          const base64 = await toBase64(bf.file);
          const format = bf.file.type === "application/pdf" ? "pdf" : bf.file.type.split("/")[1] || "jpeg";
          return { image_base64: base64, image_format: format, id_type: bf.idType };
        })
      );

      const res = await fetch(`${API_BASE}/kyc/batch`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${apiKey}` },
        body: JSON.stringify(requests),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail?.error?.message || err.error?.message || `HTTP ${res.status}`);
      }

      const data = await res.json();
      setResults([...data.results, ...data.errors]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Batch verification failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      className="space-y-6"
    >
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Batch Verify</h1>
        <p className="text-sm text-muted mt-0.5">Verify up to {MAX_FILES} documents at once</p>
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

      {!apiKey && (
        <div className="p-4 bg-warning/10 text-warning rounded-xl border border-warning/20 text-sm flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <span>Set an API key in Settings to use batch verification</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="space-y-4">
          <div
            className="relative rounded-[16px] border-2 border-dashed border-border p-6 text-center hover:border-brand/50 hover:bg-gray-50/50 transition-all cursor-pointer"
            onClick={() => inputRef.current?.click()}
          >
            <input
              ref={inputRef}
              type="file"
              multiple
              accept="image/jpeg,image/png,image/jpg,application/pdf"
              className="hidden"
              onChange={(e) => e.target.files && addFiles(e.target.files)}
            />
            <div className="w-14 h-14 mx-auto rounded-2xl bg-brand/10 flex items-center justify-center mb-4">
              <Layers className="w-6 h-6 text-brand" />
            </div>
            <p className="text-sm font-medium">Drop documents here, or click to browse</p>
            <p className="text-xs text-muted mt-1">Add up to {MAX_FILES} documents &middot; JPEG, PNG, or PDF</p>
          </div>

          <AnimatePresence>
            {files.length > 0 && (
              <motion.div
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                className="space-y-2"
              >
                {files.map((bf, i) => (
                  <motion.div
                    key={`${bf.file.name}-${i}`}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: 8, height: 0, marginBottom: 0 }}
                    transition={{ duration: 0.2 }}
                    className="flex items-center gap-3 bg-surface border border-border rounded-xl p-3"
                  >
                    <div className="w-10 h-10 rounded-xl bg-gray-100 flex items-center justify-center text-lg shrink-0 overflow-hidden">
                      {bf.preview ? (
                        <img src={bf.preview} className="w-10 h-10 object-cover" alt="" />
                      ) : (
                        <FileText className="w-5 h-5 text-muted" />
                      )}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium truncate">{bf.file.name}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-[10px] text-muted">{(bf.file.size / 1024).toFixed(0)} KB</span>
                        <select
                          value={bf.idType}
                          onChange={(e) => updateIdType(i, e.target.value)}
                          className="text-[10px] bg-gray-50 border border-border rounded-lg px-1.5 py-0.5"
                        >
                          {DOC_TYPES.map((dt) => (
                            <option key={dt.value} value={dt.value}>{dt.label}</option>
                          ))}
                        </select>
                      </div>
                    </div>
                    <button
                      onClick={() => removeFile(i)}
                      className="p-1.5 rounded-lg hover:bg-danger/10 text-muted hover:text-danger transition-colors"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </motion.div>
                ))}
              </motion.div>
            )}
          </AnimatePresence>

          <motion.button
            whileHover={files.length > 0 && !loading && apiKey ? { scale: 1.01 } : {}}
            whileTap={files.length > 0 && !loading && apiKey ? { scale: 0.99 } : {}}
            onClick={handleSubmit}
            disabled={files.length === 0 || loading || !apiKey}
            className="w-full py-3 px-4 bg-brand text-white rounded-xl font-medium text-sm disabled:opacity-40 disabled:cursor-not-allowed hover:bg-brand-hover transition-colors flex items-center justify-center gap-2"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Verifying {files.length} document{files.length > 1 ? "s" : ""}...
              </>
            ) : (
              <>
                <Shield className="w-4 h-4" />
                Verify {files.length > 0 ? `${files.length} Document${files.length > 1 ? "s" : ""}` : "Documents"}
                <ArrowRight className="w-3.5 h-3.5" />
              </>
            )}
          </motion.button>
        </div>

        <div>
          <AnimatePresence mode="wait">
            {!results && !loading && !error && (
              <motion.div
                key="empty"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="h-full min-h-[300px] flex items-center justify-center"
              >
                <div className="text-center max-w-sm">
                  <div className="w-14 h-14 mx-auto rounded-2xl bg-gray-100 flex items-center justify-center mb-4">
                    <Files className="w-6 h-6 text-muted" />
                  </div>
                  <p className="text-sm font-medium text-muted">No results yet</p>
                  <p className="text-xs text-muted mt-1">Add documents and run batch verification</p>
                </div>
              </motion.div>
            )}

            {loading && (
              <motion.div
                key="loading"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="h-full min-h-[300px] flex items-center justify-center"
              >
                <div className="text-center">
                  <Loader2 className="w-8 h-8 animate-spin text-brand mx-auto mb-3" />
                  <p className="text-sm font-medium text-muted">Processing batch...</p>
                  <p className="text-xs text-muted mt-1">{files.length} document{files.length > 1 ? "s" : ""} in queue</p>
                </div>
              </motion.div>
            )}

            {results && !loading && (
              <motion.div
                key="results"
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
                className="space-y-3"
              >
                <Card delay={0} className="!p-3 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <FileCheck className="w-4 h-4 text-brand" />
                    <span className="text-sm font-medium">Results</span>
                  </div>
                  <div className="flex items-center gap-2 text-xs">
                    <span className="text-success font-medium">{results.filter((r) => r.status === "COMPLETED").length} completed</span>
                    <span className="text-muted">/</span>
                    <span className="text-danger font-medium">{results.filter((r) => r.status !== "COMPLETED").length} failed</span>
                  </div>
                </Card>

                {results.map((item) => (
                  <motion.div
                    key={item.index}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: item.index * 0.06 }}
                  >
                    <Card delay={0} className={item.status === "COMPLETED" ? "" : "border-danger/20"}>
                      <div className="flex items-center justify-between mb-3">
                        <div className="flex items-center gap-2">
                          <StatusDot status={item.status === "COMPLETED" ? "authentic" : "failed"} />
                          <span className="text-sm font-medium">Document {item.index + 1}</span>
                        </div>
                        <Badge variant={item.status === "COMPLETED" ? "success" : "danger"}>
                          {item.status}
                        </Badge>
                      </div>

                      {item.status === "COMPLETED" && item.result && (
                        <div className="space-y-2">
                          <div className="flex items-center gap-3 text-xs">
                            <span className="text-muted">Type:</span>
                            <span className="font-medium">{item.result.document_type}</span>
                          </div>
                          <div className="flex items-center gap-3 text-xs">
                            <span className="text-muted">Authentic:</span>
                            <span className={`font-medium flex items-center gap-1 ${item.result.is_authentic ? "text-success" : "text-danger"}`}>
                              {item.result.is_authentic ? (
                                <CheckCircle className="w-3 h-3" />
                              ) : (
                                <XCircle className="w-3 h-3" />
                              )}
                              {item.result.is_authentic ? "Yes" : "No"}
                            </span>
                          </div>
                          <div className="flex items-center gap-3 text-xs">
                            <span className="text-muted">Score:</span>
                            <span className="font-medium">{((item.result.authentication_score || 0) * 100).toFixed(0)}%</span>
                          </div>
                          {item.result.extracted_fields && (
                            <div className="flex flex-wrap gap-1 mt-1 pt-2 border-t border-border">
                              {Object.entries(item.result.extracted_fields).slice(0, 5).map(([k, v]) => (
                                <span key={k} className="px-1.5 py-0.5 bg-gray-100 text-[10px] rounded-lg">
                                  {k.replace(/_/g, " ")}: {String(v.value).slice(0, 24)}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      )}

                      {item.status === "FAILED" && (
                        <p className="text-xs text-danger">
                          {typeof item.error === "object" && item.error !== null ? JSON.stringify(item.error) : String(item.error)}
                        </p>
                      )}
                    </Card>
                  </motion.div>
                ))}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </motion.div>
  );
}
