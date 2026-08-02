import type { PatchStatus, PrStatus, Severity } from "../api/types";
import { SEVERITY_BG_CLASS, SEVERITY_LABEL } from "../lib/severity";

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span className="inline-flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wide text-ink">
      <span className={`h-2 w-2 rounded-full ${SEVERITY_BG_CLASS[severity]}`} />
      {SEVERITY_LABEL[severity]}
    </span>
  );
}

const PATCH_STATUS_STYLE: Record<PatchStatus, { label: string; className: string }> = {
  generated: { label: "Generated", className: "text-inkDim border-borderStrong" },
  verifying: { label: "Verifying", className: "text-accent border-accentDim" },
  passed: { label: "Passed", className: "text-success border-success/40" },
  failed: { label: "Failed", className: "text-critical border-critical/40" },
  needs_manual_review: { label: "Needs review", className: "text-medium border-medium/40" }
};

export function PatchStatusBadge({ status }: { status: PatchStatus }) {
  const style = PATCH_STATUS_STYLE[status];
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wide ${style.className}`}>
      {style.label}
    </span>
  );
}

const PR_STATUS_STYLE: Record<PrStatus, { label: string; className: string }> = {
  not_attempted: { label: "No PR yet", className: "text-inkFaint border-borderStrong" },
  opened: { label: "PR opened", className: "text-success border-success/40" },
  failed: { label: "PR failed", className: "text-critical border-critical/40" }
};

export function PrStatusBadge({ status }: { status: PrStatus }) {
  const style = PR_STATUS_STYLE[status];
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wide ${style.className}`}>
      {style.label}
    </span>
  );
}
