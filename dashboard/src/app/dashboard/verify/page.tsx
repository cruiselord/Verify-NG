"use client";

import { useState, useRef, useEffect, DragEvent, ChangeEvent } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Upload, FileText, Shield, CheckCircle, XCircle, AlertTriangle,
  Scan, Brain, Fingerprint, FileCheck, Loader2, Eye, ChevronDown,
  Copy, Download, ArrowRight, Sparkles, Clock,
} from "lucide-react";
import { useAuth } from "@/lib/auth";
import { VerificationDetail } from "@/lib/api";
import { Card } from "@/app/dashboard/components/ui/card";
import { Badge, StatusDot } from "@/app/dashboard/components/ui/badge";
import { Pipeline, PipelineStep } from "@/app/dashboard/components/ui/pipeline";

const DOC_TYPES = [
  { value: "AUTO", label: "Auto Detect", stable: true },
  { value: "NIN", label: "NIN Slip / National ID", stable: true },
  { value: "PASSPORT", label: "International Passport", stable: true },
  { value: "DL", label: "Driver's Licence", stable: true },
  { value: "VOTERS_CARD", label: "Voter's Card (PVC)", stable: false },
  { value: "BVN_CARD", label: "BVN Card", stable: false },
  { value: "CAC_CERTIFICATE", label: "CAC Certificate", stable: false },
  { value: "RESIDENCE_PERMIT", label: "Residence Permit", stable: false },
  { value: "ECOWAS_CARD", label: "ECOWAS Card", stable: false },
  { value: "BIRTH_CERTIFICATE", label: "Birth Certificate", stable: false },
  { value: "TIN_CERTIFICATE", label: "TIN Certificate", stable: false },
  { value: "EMPLOYEE_ID", label: "Employee ID", stable: false },
  { value: "STUDENT_ID", label: "Student ID", stable: false },
  { value: "UTILITY_BILL", label: "Utility Bill", stable: false },
  { value: "BANK_STATEMENT", label: "Bank Statement", stable: false },
  { value: "CAC_STATUS_REPORT", label: "CAC Status Report", stable: false },
  { value: "CAC_FORM_CO7", label: "CAC Form CO7", stable: false },
  { value: "CAC_FORM_1_1", label: "CAC Form 1.1", stable: false },
];

const DOC_TYPE_MAP: Record<string, string> = {
  NIN: "NIN", PASSPORT: "PASSPORT", DL: "DL",
  VOTERS_CARD: "PVC", BVN_CARD: "BVN", CAC_CERTIFICATE: "CAC",
};

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-f345.up.railway.app";

function normalizeVerification(data: Record<string, unknown>): VerificationDetail {
  return {
    id: (data.id || data.verification_id || "") as string,
    document_type: data.document_type as string,
    status: data.status as string,
    is_authentic: data.is_authentic as boolean | null,
    authentication_score: data.authentication_score as number | null,
    authentication_status: data.authentication_status as string | null,
    extracted_fields: (data.fields || data.extracted_fields || null) as Record<string, { value: string; confidence: number }> | null,
    validation_result: (data.validation || data.validation_result || null) as VerificationDetail["validation_result"],
    fraud_check_result: (data.fraud_check || data.fraud_check_result || null) as VerificationDetail["fraud_check_result"],
    raw_content: (data.raw_content || null) as string | null,
    created_at: (data.created_at as string) || "",
    processing_time_ms: (data.processing_time_ms as number) || 0,
  };
}

export default function VerifyPage() {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [idType, setIdType] = useState("AUTO");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<VerificationDetail | null>(null);
  const [error, setError] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const [sandboxMode, setSandboxMode] = useState(false);
  const [pipelineSteps, setPipelineSteps] = useState<PipelineStep[]>([]);
  const [retryAfter, setRetryAfter] = useState(0);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const { apiKey, token } = useAuth();

  useEffect(() => {
    return () => { if (intervalRef.current) clearInterval(intervalRef.current); };
  }, []);

  useEffect(() => {
    if (retryAfter > 0) {
      intervalRef.current = setInterval(() => {
        setRetryAfter((prev) => {
          if (prev <= 1) {
            if (intervalRef.current) clearInterval(intervalRef.current);
            return 0;
          }
          return prev - 1;
        });
      }, 1000);
    }
    return () => { if (intervalRef.current) clearInterval(intervalRef.current); };
  }, [retryAfter > 0]);

  const effectiveKey = apiKey || (typeof window !== "undefined" ? localStorage.getItem("api_key") : null);
  const effectiveToken = token || (typeof window !== "undefined" ? localStorage.getItem("access_token") : null);
  const authHeader = effectiveKey ? `Bearer ${effectiveKey}` : effectiveToken ? `Bearer ${effectiveToken}` : null;

  const handleFile = (f: File) => {
    if (!f.type.startsWith("image/") && f.type !== "application/pdf") {
      setError("Please upload an image (JPEG, PNG) or PDF file");
      return;
    }
    if (f.size > 10 * 1024 * 1024) {
      setError("File exceeds 10MB limit");
      return;
    }
    setFile(f);
    setError("");
    setResult(null);
    if (f.type.startsWith("image/")) {
      const reader = new FileReader();
      reader.onload = (e) => setPreview(e.target?.result as string);
      reader.readAsDataURL(f);
    } else {
      setPreview(null);
    }
  };

  const handleDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files[0];
    if (f) handleFile(f);
  };

  const handleDragOver = (e: DragEvent) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = () => setDragOver(false);

  const handleInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) handleFile(f);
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

  const runPipeline = async () => {
    if (!file || !authHeader) return;
    setLoading(true);
    setError("");
    setResult(null);
    setRetryAfter(0);

    const steps: PipelineStep[] = [
      { id: "upload", label: "Uploading document", status: "running" },
      { id: "enhance", label: "Enhancing image", status: "pending" },
      { id: "detect", label: "Detecting document type", status: "pending" },
      { id: "ocr", label: "Running OCR extraction", status: "pending" },
      { id: "forgery", label: "Forgery analysis", status: "pending" },
      { id: "validate", label: "Validating fields", status: "pending" },
      { id: "audit", label: "Creating audit record", status: "pending" },
      { id: "done", label: "Complete", status: "pending" },
    ];
    setPipelineSteps(steps);

    const advance = (ids: string[]) => {
      setPipelineSteps((prev) =>
        prev.map((s) => {
          if (ids.includes(s.id)) return { ...s, status: "running" as const };
          const idx = prev.findIndex((p) => p.id === s.id);
          const targetIdx = Math.min(...ids.map((id) => prev.findIndex((p) => p.id === id)));
          if (idx < targetIdx) return { ...s, status: "done" as const };
          return s;
        })
      );
    };

    const fail = (id: string) => {
      setPipelineSteps((prev) =>
        prev.map((s) => (s.id === id ? { ...s, status: "error" as const } : s))
      );
    };

    try {
      advance(["upload"]);
      await new Promise((r) => setTimeout(r, 200));
      advance(["enhance"]);
      const base64 = await toBase64(file);
      const format = file.type === "application/pdf" ? "pdf" : file.type.split("/")[1] || "jpeg";
      await new Promise((r) => setTimeout(r, 150));

      advance(["detect", "ocr"]);

      if (sandboxMode) {
        const sandboxIdType = idType === "AUTO" ? "NIN" : (DOC_TYPE_MAP[idType] || idType);
        const res = await fetch(`${API_BASE}/sandbox/verify`, {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: authHeader },
          body: JSON.stringify({ id_type: sandboxIdType }),
        });
        if (res.status === 429) {
          const retry = parseInt(res.headers.get("Retry-After") || "30", 10);
          setRetryAfter(retry);
          throw new Error(`Rate limit exceeded. Retry in ${retry}s`);
        }
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail || err.error?.message || `HTTP ${res.status}`);
        }
        const data = await res.json();
        advance(["forgery", "validate", "audit"]);
        await new Promise((r) => setTimeout(r, 200));
        advance(["done"]);
        await new Promise((r) => setTimeout(r, 150));
        setResult(normalizeVerification(data));
      } else {
        const res = await fetch(`${API_BASE}/kyc/verify`, {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: authHeader },
          body: JSON.stringify({ image_base64: base64, image_format: format, id_type: idType }),
        });
        if (res.status === 429) {
          const retry = parseInt(res.headers.get("Retry-After") || "30", 10);
          setRetryAfter(retry);
          throw new Error(`Rate limit exceeded. Retry in ${retry}s`);
        }
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.detail?.error?.message || err.error?.message || `HTTP ${res.status}`);
        }
        const data = await res.json();
        advance(["forgery", "validate", "audit"]);
        await new Promise((r) => setTimeout(r, 200));
        advance(["done"]);
        await new Promise((r) => setTimeout(r, 150));
        setResult(normalizeVerification(data));
      }
    } catch (err) {
      fail("ocr");
      setError(err instanceof Error ? err.message : "Verification failed");
    } finally {
      setLoading(false);
    }
  };

  const fieldConfidenceColor = (conf: number) => {
    if (conf >= 0.9) return "text-success";
    if (conf >= 0.7) return "text-warning";
    return "text-danger";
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
          <h1 className="text-2xl font-bold tracking-tight">Verify Document</h1>
          <p className="text-sm text-muted mt-0.5">Upload a Nigerian identity document for AI verification</p>
        </div>
        <label className="flex items-center gap-2.5 cursor-pointer select-none">
          <span className={`text-xs font-medium transition-colors ${!sandboxMode ? "text-muted" : "text-brand"}`}>
            Sandbox
          </span>
          <div
            className={`relative w-11 h-6 rounded-full transition-colors ${sandboxMode ? "bg-brand" : "bg-gray-200"}`}
            onClick={() => setSandboxMode(!sandboxMode)}
          >
            <motion.div
              animate={{ x: sandboxMode ? 22 : 2 }}
              transition={{ type: "spring", stiffness: 500, damping: 25 }}
              className="absolute top-1 w-4 h-4 bg-white rounded-full shadow-sm"
            />
          </div>
          <span className={`text-xs font-medium transition-colors ${sandboxMode ? "text-muted" : "text-brand"}`}>
            Live
          </span>
        </label>
      </div>

      {!authHeader && (
        <div className="p-4 bg-warning/10 text-warning rounded-xl border border-warning/20 text-sm flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <div>
            <p className="font-medium">No authentication configured</p>
            <p className="text-xs mt-0.5">
              Go to <a href="/dashboard/settings" className="underline font-medium">Settings</a> to create an API key, or sign in with your email.
            </p>
          </div>
        </div>
      )}

      {retryAfter > 0 && (
        <motion.div
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          className="p-4 bg-amber-50 text-amber-800 rounded-xl border border-amber-200 text-sm flex items-start gap-3"
        >
          <Clock className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <div>
            <p className="font-medium">Rate limit reached</p>
            <p className="text-xs mt-0.5">
              You can try again in <span className="font-mono font-bold text-base">{retryAfter}</span> second{retryAfter !== 1 ? "s" : ""}
            </p>
          </div>
        </motion.div>
      )}

      {error && retryAfter === 0 && (
        <motion.div
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          className="p-4 bg-danger/10 text-danger rounded-xl border border-danger/20 text-sm flex items-start gap-3"
        >
          <XCircle className="w-5 h-5 flex-shrink-0 mt-0.5" />
          <span>{error}</span>
        </motion.div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <div
            className={`relative rounded-[16px] border-2 border-dashed p-6 text-center transition-all cursor-pointer
              ${dragOver ? "border-brand bg-brand/5 scale-[1.01]" : "border-border hover:border-brand/50 hover:bg-gray-50/50"}
              ${preview ? "p-3" : "py-16"}`}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onClick={() => inputRef.current?.click()}
          >
            <input
              ref={inputRef}
              type="file"
              accept="image/jpeg,image/png,image/jpg,application/pdf"
              className="hidden"
              onChange={handleInputChange}
            />

            {preview ? (
              <div className="space-y-3">
                <motion.img
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  src={preview}
                  alt="Preview"
                  className="max-h-72 mx-auto rounded-xl object-contain"
                />
                <div className="flex items-center justify-center gap-2 text-xs text-muted">
                  <FileText className="w-3.5 h-3.5" />
                  <span>{file?.name}</span>
                  <span className="w-px h-3 bg-border" />
                  <span>{((file?.size || 0) / 1024).toFixed(1)} KB</span>
                </div>
              </div>
            ) : (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="space-y-4"
              >
                <div className="w-16 h-16 mx-auto rounded-2xl bg-brand/10 flex items-center justify-center">
                  <Upload className="w-7 h-7 text-brand" />
                </div>
                <div>
                  <p className="text-sm font-medium">
                    {dragOver ? "Drop to upload" : "Drop image here, or click to browse"}
                  </p>
                  <p className="text-xs text-muted mt-1">JPEG, PNG, or PDF &middot; Max 10MB</p>
                </div>
              </motion.div>
            )}
          </div>

          <div className="space-y-3">
            <label className="text-xs font-medium text-muted uppercase tracking-wide">Document Type</label>
            <select
              value={idType}
              onChange={(e) => setIdType(e.target.value)}
              className="w-full px-3.5 py-2.5 bg-surface border border-border rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-brand/30 focus:border-brand transition-shadow"
            >
              {DOC_TYPES.map((dt) => (
                <option key={dt.value} value={dt.value}>
                  {dt.label}{!dt.stable ? " (experimental)" : ""}
                </option>
              ))}
            </select>
          </div>

          <motion.button
            whileHover={file && !loading && !retryAfter && authHeader ? { scale: 1.01 } : {}}
            whileTap={file && !loading && !retryAfter && authHeader ? { scale: 0.99 } : {}}
            onClick={runPipeline}
            disabled={!file || loading || !!retryAfter || !authHeader}
            className="w-full py-3 px-4 bg-brand text-white rounded-xl font-medium text-sm 
              disabled:opacity-40 disabled:cursor-not-allowed 
              hover:bg-brand-hover transition-colors flex items-center justify-center gap-2"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Processing...
              </>
            ) : retryAfter > 0 ? (
              <>
                <Clock className="w-4 h-4" />
                Retry in {retryAfter}s
              </>
            ) : (
              <>
                <Shield className="w-4 h-4" />
                {sandboxMode ? "Verify in Sandbox" : "Verify Document"}
                <ArrowRight className="w-3.5 h-3.5" />
              </>
            )}
          </motion.button>
        </div>

        <div className="lg:col-span-3 space-y-4">
          <AnimatePresence mode="wait">
            {!result && !loading && !error && retryAfter === 0 && (
              <motion.div
                key="empty"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="h-full min-h-[400px] flex items-center justify-center"
              >
                <div className="text-center max-w-sm">
                  <div className="w-16 h-16 mx-auto rounded-2xl bg-gray-100 flex items-center justify-center mb-4">
                    <Eye className="w-7 h-7 text-gray-400" />
                  </div>
                  <p className="text-sm font-medium text-muted">Awaiting document</p>
                  <p className="text-xs text-muted mt-1">
                    Upload a document and click verify to see AI analysis results
                  </p>
                </div>
              </motion.div>
            )}

            {loading && (
              <motion.div
                key="pipeline"
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
              >
                <Card>
                  <div className="flex items-center gap-2 mb-4">
                    <Sparkles className="w-4 h-4 text-brand" />
                    <h2 className="font-semibold text-sm">AI Analysis Pipeline</h2>
                  </div>
                  <Pipeline steps={pipelineSteps} />
                </Card>
              </motion.div>
            )}

            {result && !loading && (
              <motion.div
                key="result"
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
                className="space-y-4"
              >
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <Card delay={0} className="!p-4">
                    <div className="flex items-center gap-3">
                      <div className={`p-2 rounded-xl ${result.is_authentic ? "bg-success/10" : "bg-danger/10"}`}>
                        {result.is_authentic ? (
                          <Shield className="w-5 h-5 text-success" />
                        ) : (
                          <XCircle className="w-5 h-5 text-danger" />
                        )}
                      </div>
                      <div>
                        <p className="text-xs text-muted">Identity</p>
                        <p className="text-sm font-bold">{result.is_authentic ? "Authentic" : result.authentication_status || "Unknown"}</p>
                      </div>
                    </div>
                    {result.authentication_score && (
                      <div className="mt-3 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                        <motion.div
                          initial={{ width: 0 }}
                          animate={{ width: `${result.authentication_score * 100}%` }}
                          transition={{ duration: 0.6, delay: 0.2 }}
                          className={`h-full rounded-full ${result.authentication_score >= 0.8 ? "bg-success" : result.authentication_score >= 0.6 ? "bg-warning" : "bg-danger"}`}
                        />
                      </div>
                    )}
                  </Card>

                  <Card delay={0.05} className="!p-4">
                    <div className="flex items-center gap-3">
                      <div className={`p-2 rounded-xl ${(result.fraud_check_result?.score || 0) >= 0.7 ? "bg-success/10" : "bg-warning/10"}`}>
                        <Fingerprint className={`w-5 h-5 ${(result.fraud_check_result?.score || 0) >= 0.7 ? "text-success" : "text-warning"}`} />
                      </div>
                      <div>
                        <p className="text-xs text-muted">Fraud Risk</p>
                        <p className="text-sm font-bold">
                          {(result.fraud_check_result?.score || 0) >= 0.8 ? "Low" : (result.fraud_check_result?.score || 0) >= 0.6 ? "Medium" : "High"}
                        </p>
                      </div>
                    </div>
                    <div className="mt-3 flex items-center gap-2 text-xs text-muted">
                      <Scan className="w-3 h-3" />
                      Score: {((result.fraud_check_result?.score || 0) * 100).toFixed(0)}%
                    </div>
                  </Card>

                  <Card delay={0.1} className="!p-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-xl bg-info/10">
                        <FileCheck className="w-5 h-5 text-info" />
                      </div>
                      <div>
                        <p className="text-xs text-muted">Document</p>
                        <p className="text-sm font-bold">{result.document_type}</p>
                      </div>
                    </div>
                    <div className="mt-3 flex items-center gap-2 text-xs text-muted">
                      <ClockIcon />
                      <span>{result.processing_time_ms}ms</span>
                    </div>
                  </Card>
                </div>

                {result.extracted_fields && Object.keys(result.extracted_fields).length > 0 && (
                  <Card delay={0.15}>
                    <div className="flex items-center justify-between mb-4">
                      <h2 className="font-semibold text-sm">Extracted Fields</h2>
                      <Badge variant={result.validation_result?.all_valid ? "success" : "warning"}>
                        {result.validation_result?.all_valid ? "Valid" : "Issues Found"}
                      </Badge>
                    </div>
                    <div className="space-y-0.5">
                      {Object.entries(result.extracted_fields).map(([key, field], i) => (
                        <motion.div
                          key={key}
                          initial={{ opacity: 0, x: -8 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ delay: 0.2 + i * 0.02 }}
                          className="flex items-center justify-between py-2.5 px-3 rounded-xl hover:bg-gray-50 transition-colors"
                        >
                          <div className="flex items-center gap-3">
                            <CheckCircle className={`w-3.5 h-3.5 ${field.confidence >= 0.7 ? "text-success" : "text-warning"}`} />
                            <div>
                              <p className="text-xs font-medium text-muted uppercase tracking-wide">{key.replace(/_/g, " ")}</p>
                              <p className="text-sm font-medium">{field.value}</p>
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            <div className="w-16 h-1.5 bg-gray-100 rounded-full overflow-hidden hidden sm:block">
                              <motion.div
                                initial={{ width: 0 }}
                                animate={{ width: `${field.confidence * 100}%` }}
                                transition={{ duration: 0.4, delay: 0.3 + i * 0.02 }}
                                className={`h-full rounded-full ${field.confidence >= 0.9 ? "bg-success" : field.confidence >= 0.7 ? "bg-warning" : "bg-danger"}`}
                              />
                            </div>
                            <span className={`text-xs font-mono font-medium ${fieldConfidenceColor(field.confidence)}`}>
                              {(field.confidence * 100).toFixed(0)}%
                            </span>
                          </div>
                        </motion.div>
                      ))}
                    </div>
                  </Card>
                )}

                {result.raw_content && (
                  <Card delay={0.2}>
                    <details className="group">
                      <summary className="flex items-center justify-between cursor-pointer text-sm font-semibold list-none">
                        <span>Raw OCR Text</span>
                        <ChevronDown className="w-4 h-4 text-muted group-open:rotate-180 transition-transform" />
                      </summary>
                      <pre className="mt-3 text-xs bg-gray-50 p-3 rounded-xl overflow-x-auto font-mono leading-relaxed whitespace-pre-wrap max-h-48">
                        {result.raw_content}
                      </pre>
                    </details>
                  </Card>
                )}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </motion.div>
  );
}

function ClockIcon() {
  return (
    <svg className="w-3 h-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="12" cy="12" r="10" />
      <polyline points="12,6 12,12 16,14" />
    </svg>
  );
}
