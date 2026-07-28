"use client";

export function Badge({ children, variant = "default", className = "" }: {
  children: React.ReactNode;
  variant?: "default" | "success" | "warning" | "danger" | "info" | "brand";
  className?: string;
}) {
  const variants: Record<string, string> = {
    default: "bg-gray-100 text-gray-600",
    success: "bg-success/10 text-success",
    warning: "bg-warning/10 text-warning",
    danger: "bg-danger/10 text-danger",
    info: "bg-info/10 text-info",
    brand: "bg-brand/10 text-brand",
  };

  return (
    <span className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-full ${variants[variant]} ${className}`}>
      {children}
    </span>
  );
}

export function StatusDot({ status }: { status: "authentic" | "suspicious" | "failed" | "pending" }) {
  const colors: Record<string, string> = {
    authentic: "bg-success",
    suspicious: "bg-warning",
    failed: "bg-danger",
    pending: "bg-muted",
  };

  return (
    <span className={`inline-block w-2 h-2 rounded-full ${colors[status]} animate-pulse-glow`} />
  );
}
