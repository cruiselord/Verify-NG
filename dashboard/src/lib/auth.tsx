"use client";

import { createContext, useContext, useState, useEffect, ReactNode, useCallback } from "react";
import { api, MeResponse } from "./api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "https://verify-api-production-243f.up.railway.app";

interface AuthContextValue {
  apiKey: string | null;
  token: string | null;
  isAuthenticated: boolean;
  profile: MeResponse | null;
  login: (key: string) => Promise<void>;
  loginWithEmail: (token: string) => Promise<void>;
  setApiKey: (key: string) => void;
  logout: () => void;
  isLoading: boolean;
  refreshProfile: () => Promise<MeResponse | null>;
}

const AuthContext = createContext<AuthContextValue>({
  apiKey: null,
  token: null,
  isAuthenticated: false,
  profile: null,
  login: async () => {},
  loginWithEmail: async () => {},
  setApiKey: () => {},
  logout: () => {},
  isLoading: true,
  refreshProfile: async () => null,
});

export function AuthProvider({ children }: { children: ReactNode }) {
  const [apiKey, setApiKeyState] = useState<string | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [profile, setProfile] = useState<MeResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const storeApiKey = useCallback((key: string) => {
    localStorage.setItem("api_key", key);
    setApiKeyState(key);
  }, []);

  const refreshProfile = useCallback(async () => {
    const t = token || localStorage.getItem("access_token");
    if (t) {
      try {
        const p = await api.getMe(t);
        setProfile(p);
        return p;
      } catch {
        localStorage.removeItem("access_token");
        setToken(null);
      }
    }
    return null;
  }, [token]);

  useEffect(() => {
    const storedKey = localStorage.getItem("api_key");
    const storedToken = localStorage.getItem("access_token");

    if (storedKey) {
      setApiKeyState(storedKey);
    }
    if (storedToken) {
      setToken(storedToken);
    }

    const provisionKey = async (t: string) => {
      try {
        const res = await fetch(`${API_BASE}/auth/provision-key`, {
          method: "POST",
          headers: { "Content-Type": "application/json", Authorization: `Bearer ${t}` },
        });
        if (res.ok) {
          const data = await res.json();
          localStorage.setItem("api_key", data.raw_key);
          setApiKeyState(data.raw_key);
        }
      } catch {
        // provisioning is optional
      }
    };

    if (storedToken) {
      if (!storedKey) {
        provisionKey(storedToken);
      }
      api.getMe(storedToken)
        .then((p) => setProfile(p))
        .catch(() => {
          localStorage.removeItem("access_token");
          setToken(null);
          if (!storedKey) {
            setIsLoading(false);
          }
        })
        .finally(() => setIsLoading(false));
    } else if (storedKey) {
      api.health()
        .then(() => {})
        .catch(() => localStorage.removeItem("api_key"))
        .finally(() => setIsLoading(false));
    } else {
      setIsLoading(false);
    }
  }, []);

  const login = async (key: string) => {
    const testResult = await api.health();
    if (testResult.status !== "ok") throw new Error("API is not available");
    storeApiKey(key);
  };

  const loginWithEmail = async (t: string) => {
    localStorage.setItem("access_token", t);
    setToken(t);
    try {
      const p = await api.getMe(t);
      setProfile(p);
    } catch {
      // continue anyway
    }
    try {
      const res = await fetch(`${API_BASE}/auth/provision-key`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${t}` },
      });
      if (res.ok) {
        const data = await res.json();
        localStorage.setItem("api_key", data.raw_key);
        setApiKeyState(data.raw_key);
      }
    } catch {
      // provisioning is optional
    }
  };

  const logout = () => {
    localStorage.removeItem("api_key");
    localStorage.removeItem("access_token");
    setApiKeyState(null);
    setToken(null);
    setProfile(null);
  };

  return (
    <AuthContext.Provider value={{
      apiKey,
      token,
      isAuthenticated: !!apiKey || !!token,
      profile,
      login,
      loginWithEmail,
      setApiKey: storeApiKey,
      logout,
      isLoading,
      refreshProfile,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
