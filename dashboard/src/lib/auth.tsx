"use client";

import { createContext, useContext, useState, useEffect, ReactNode, useCallback } from "react";
import { api, MeResponse } from "./api";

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
        // token expired
      }
    }
    return null;
  }, [token]);

  useEffect(() => {
    const storedKey = localStorage.getItem("api_key");
    const storedToken = localStorage.getItem("access_token");

    if (storedToken) {
      setToken(storedToken);
      api.getMe(storedToken)
        .then((p) => {
          setProfile(p);
          if (storedKey) {
            setApiKeyState(storedKey);
          }
        })
        .catch(() => {
          localStorage.removeItem("access_token");
          if (storedKey) {
            api.health().then(() => setApiKeyState(storedKey)).catch(() => {}).finally(() => setIsLoading(false));
          } else {
            setIsLoading(false);
          }
        })
        .finally(() => setIsLoading(false));
    } else if (storedKey) {
      setApiKeyState(storedKey);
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
