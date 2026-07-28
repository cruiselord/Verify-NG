"use client";

import { ReactNode, useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import {
  LayoutDashboard, Search, Bell, Shield, ChevronDown,
  FileCheck, Files, Users, ScrollText, ShieldAlert,
  BarChart3, Key, Settings, LogOut, Menu, X,
  Activity,
} from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

const navItems = [
  { href: "/dashboard/overview", label: "Overview", icon: LayoutDashboard },
  { href: "/dashboard/verify", label: "Verify", icon: FileCheck },
  { href: "/dashboard/batch", label: "Batch", icon: Files },
  { href: "/dashboard/verifications", label: "Verifications", icon: ScrollText },
  { href: "/dashboard/audit", label: "Audit", icon: ShieldAlert },
  { href: "/dashboard/settings", label: "Settings", icon: Settings },
];

export default function DashboardLayout({ children }: { children: ReactNode }) {
  const { isAuthenticated, isLoading, logout, profile, refreshProfile } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isLoading, isAuthenticated, router]);

  useEffect(() => {
    if (isAuthenticated && !profile) {
      refreshProfile();
    }
  }, [isAuthenticated, profile, refreshProfile]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-bg">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 border-2 border-brand border-t-transparent rounded-full animate-spin" />
          <p className="text-sm text-muted">Loading...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) return null;

  return (
    <div className="min-h-screen bg-bg flex">
      <AnimatePresence>
        {sidebarOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-20 bg-black/20 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}
      </AnimatePresence>

      <aside className={`fixed inset-y-0 left-0 z-30 w-64 bg-surface border-r border-border flex flex-col ${sidebarOpen ? "translate-x-0" : "-translate-x-full"} lg:translate-x-0 transition-transform duration-200 lg:static lg:inset-auto`}>
        <div className="p-5 border-b border-border flex items-center justify-between">
          <div>
            <h1 className="text-lg font-bold tracking-tight">VerifyNG</h1>
            <p className="text-xs text-muted">Compliance Dashboard</p>
          </div>
          <button onClick={() => setSidebarOpen(false)} className="text-muted lg:hidden">
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto no-scrollbar">
          {navItems.map((item) => {
            const isActive = pathname === item.href;
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setSidebarOpen(false)}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? "bg-brand/10 text-brand"
                    : "text-muted hover:text-text hover:bg-gray-100"
                }`}
              >
                <Icon className="w-4 h-4" />
                {item.label}
                {isActive && (
                  <motion.div
                    layoutId="nav-indicator"
                    className="ml-auto w-1.5 h-1.5 rounded-full bg-brand"
                  />
                )}
              </Link>
            );
          })}
        </nav>

        <div className="p-3 border-t border-border">
          <div className="px-3 py-2.5 rounded-xl bg-gray-50">
            <div className="flex items-center gap-2 text-xs text-muted mb-1">
              <Activity className="w-3 h-3" />
              <span>API Status</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-success animate-pulse" />
              <span className="text-xs font-medium text-success">Online</span>
            </div>
          </div>
          <button
            onClick={logout}
            className="flex items-center gap-3 w-full text-left mt-1 px-3 py-2.5 rounded-xl text-sm text-muted hover:text-danger hover:bg-danger/5 transition-all"
          >
            <LogOut className="w-4 h-4" />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-h-screen">
        <header className="sticky top-0 z-10 bg-surface/80 backdrop-blur-lg border-b border-border px-4 sm:px-6 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={() => setSidebarOpen(true)} className="text-muted lg:hidden">
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs text-muted bg-gray-100 rounded-lg px-3 py-1.5">
              <Search className="w-3.5 h-3.5" />
              <span>Search verifications...</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button className="relative p-2 text-muted hover:text-text rounded-xl hover:bg-gray-100 transition-colors">
              <Bell className="w-4 h-4" />
              <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-danger" />
            </button>
            {profile?.customer && (
              <div className="flex items-center gap-2.5">
                <div className="hidden sm:block text-right">
                  <p className="text-xs font-medium">{profile.customer.company_name}</p>
                  <p className="text-[10px] text-muted capitalize">{profile.customer.plan_id} Plan</p>
                </div>
                <div className="w-8 h-8 rounded-full bg-brand/10 flex items-center justify-center">
                  <span className="text-xs font-bold text-brand">
                    {profile.customer.company_name?.charAt(0) || "V"}
                  </span>
                </div>
              </div>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl mx-auto w-full">
          {children}
        </main>
      </div>
    </div>
  );
}
