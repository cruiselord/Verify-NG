"use client";

import { motion, AnimatePresence } from "framer-motion";
import { Check, Loader2 } from "lucide-react";

export interface PipelineStep {
  id: string;
  label: string;
  status: "pending" | "running" | "done" | "error";
}

export function Pipeline({ steps, className = "" }: { steps: PipelineStep[]; className?: string }) {
  return (
    <div className={`space-y-3 ${className}`}>
      <AnimatePresence mode="wait">
        {steps.map((step, i) => (
          <motion.div
            key={step.id}
            initial={{ opacity: 0, x: -12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.3, delay: i * 0.08, ease: [0.16, 1, 0.3, 1] }}
            className={`flex items-center gap-3 px-4 py-2.5 rounded-xl border transition-all ${
              step.status === "done"
                ? "bg-success/5 border-success/20 text-success"
                : step.status === "running"
                ? "bg-brand/5 border-brand/20 text-brand"
                : step.status === "error"
                ? "bg-danger/5 border-danger/20 text-danger"
                : "bg-gray-50 border-gray-100 text-muted"
            }`}
          >
            <span className="flex-shrink-0 w-6 h-6 flex items-center justify-center">
              {step.status === "done" ? (
                <motion.span
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ type: "spring", stiffness: 400, damping: 15 }}
                >
                  <Check className="w-4 h-4" />
                </motion.span>
              ) : step.status === "running" ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : step.status === "error" ? (
                <span className="w-2 h-2 rounded-full bg-danger" />
              ) : (
                <span className="w-2 h-2 rounded-full bg-gray-300" />
              )}
            </span>
            <span className="text-sm font-medium">{step.label}</span>
            {step.status === "running" && (
              <motion.span
                initial={{ opacity: 0 }}
                animate={{ opacity: [0, 1, 0] }}
                transition={{ duration: 1.5, repeat: Infinity }}
                className="text-xs ml-auto"
              >
                Processing...
              </motion.span>
            )}
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}
