"use client";

import { motion } from "framer-motion";

interface CardProps {
  children: React.ReactNode;
  className?: string;
  hover?: boolean;
  delay?: number;
}

export function Card({ children, className = "", hover = false, delay = 0 }: CardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay, ease: [0.16, 1, 0.3, 1] }}
      whileHover={hover ? { y: -2, boxShadow: "0 8px 30px rgba(0,0,0,0.06)" } : undefined}
      className={`bg-surface rounded-[16px] border border-border p-5 ${hover ? "cursor-pointer transition-shadow" : ""} ${className}`}
    >
      {children}
    </motion.div>
  );
}

export function KPI({ label, value, trend, icon, color = "brand", delay = 0 }: {
  label: string;
  value: string;
  trend?: { direction: "up" | "down"; pct: string };
  icon?: React.ReactNode;
  color?: "brand" | "success" | "warning" | "danger" | "info";
  delay?: number;
}) {
  const colors: Record<string, string> = {
    brand: "bg-brand/10 text-brand",
    success: "bg-success/10 text-success",
    warning: "bg-warning/10 text-warning",
    danger: "bg-danger/10 text-danger",
    info: "bg-info/10 text-info",
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay, ease: [0.16, 1, 0.3, 1] }}
      className="bg-surface rounded-[16px] border border-border p-5"
    >
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-medium text-muted uppercase tracking-wide">{label}</span>
        {icon && <span className={`p-1.5 rounded-lg text-xs ${colors[color]}`}>{icon}</span>}
      </div>
      <div className="flex items-end gap-2">
        <span className="text-2xl font-bold tracking-tight">{value}</span>
        {trend && (
          <span className={`text-xs font-medium mb-1 ${trend.direction === "up" ? "text-success" : "text-danger"}`}>
            {trend.direction === "up" ? "↑" : "↓"} {trend.pct}
          </span>
        )}
      </div>
    </motion.div>
  );
}

export function SummaryCard({ label, value, sub, status, delay = 0 }: {
  label: string;
  value: string;
  sub?: string;
  status?: "success" | "warning" | "danger" | "info";
  delay?: number;
}) {
  const statusStyles: Record<string, string> = {
    success: "bg-success/10 text-success border-success/20",
    warning: "bg-warning/10 text-warning border-warning/20",
    danger: "bg-danger/10 text-danger border-danger/20",
    info: "bg-info/10 text-info border-info/20",
  };

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.3, delay, ease: [0.16, 1, 0.3, 1] }}
      className={`bg-surface rounded-[16px] border p-5 ${status ? statusStyles[status] : "border-border"}`}
    >
      <p className="text-xs text-muted uppercase tracking-wide mb-1">{label}</p>
      <p className="text-xl font-bold">{value}</p>
      {sub && <p className="text-xs text-muted mt-1">{sub}</p>}
    </motion.div>
  );
}
