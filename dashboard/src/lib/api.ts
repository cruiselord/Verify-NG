const API_BASE = process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-243f.up.railway.app";

interface FetchOptions {
  method?: string;
  body?: unknown;
  apiKey?: string;
  token?: string;
}

async function apiFetch<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const apiKey = options.apiKey || (typeof window !== "undefined" ? localStorage.getItem("api_key") : null);
  const token = options.token || (typeof window !== "undefined" ? localStorage.getItem("access_token") : null);

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (apiKey) {
    headers["Authorization"] = `Bearer ${apiKey}`;
  } else if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    method: options.method || "GET",
    headers,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: { message: res.statusText } }));
    throw new Error(err.error?.message || err.detail?.error?.message || `HTTP ${res.status}`);
  }

  return res.json();
}

export interface HealthCheck {
  status: string;
  models_loaded: boolean;
  version: string;
}

export interface VerificationListItem {
  id: string;
  document_type: string;
  status: string;
  is_authentic: boolean | null;
  created_at: string;
  reference_id: string | null;
}

export interface UsageStats {
  plan: string;
  monthly_quota: number;
  used: number;
  remaining: number;
  reset_date: string;
}

export interface CustomerProfile {
  id: string;
  company_name: string;
  email: string;
  plan_id: string;
  monthly_quota: number;
  current_month_usage: number;
  display_name: string;
  created_at: string;
}

export interface MeResponse {
  user: { id: string; email: string };
  customer: CustomerProfile | null;
  team_members: Array<{ id: string; email: string; display_name: string; role: string }>;
  api_keys: Array<{ id: string; key_prefix: string; name: string; environment: string; is_active: boolean; created_at: string }>;
  current_month_usage: number;
}

export interface VerificationDetail {
  id: string;
  document_type: string;
  status: string;
  is_authentic: boolean | null;
  authentication_score: number | null;
  authentication_status: string | null;
  extracted_fields: Record<string, { value: string; confidence: number }> | null;
  validation_result: { all_valid: boolean; checks: Record<string, { passed: boolean; detail: string | null }>; warnings: string[] } | null;
  fraud_check_result: { status: string; score: number; signals_detected: string[]; manual_review_recommended: boolean } | null;
  raw_content?: string | null;
  created_at: string;
  processing_time_ms: number;
}

export const api = {
  health: () => apiFetch<HealthCheck>("/health"),
  listVerifications: (params?: Record<string, string>) => {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return apiFetch<{ items: VerificationListItem[]; total: number; page: number }>(`/verifications${qs}`);
  },
  getVerification: (id: string) => apiFetch<VerificationDetail>(`/verifications/${id}`),
  getUsage: () => apiFetch<UsageStats>("/account/usage"),
  getMe: (token: string) => apiFetch<MeResponse>("/auth/me", { token }),
  createApiKey: (body: { name?: string; environment?: string }, apiKey: string) =>
    apiFetch<{ key_id: string; raw_key: string; environment: string; created_at: string }>("/account/keys", {
      method: "POST",
      body,
      apiKey,
    }),
  revokeApiKey: (keyId: string, apiKey: string) =>
    apiFetch<{ status: string }>(`/account/keys/${keyId}`, { method: "DELETE", apiKey }),
  batchVerify: (requests: Array<{ image_base64: string; image_format: string; id_type: string }>, apiKey: string) =>
    apiFetch<{ results: Array<{ index: number; status: string; result: VerificationDetail }>; errors: Array<{ index: number; status: string; error: unknown }>; total: number; completed: number; failed: number }>(
      "/kyc/batch",
      { method: "POST", body: requests, apiKey }
    ),
};
