import { useMemo, useState } from "react";
import { ArrowDown, ArrowUp, ArrowUpDown, Wrench } from "lucide-react";
import type { PatchRecord, VulnerabilityRecord } from "../api/types";
import { SEVERITY_ORDER } from "../lib/severity";
import { SeverityBadge, PatchStatusBadge } from "./Badges";

type SortKey = "severity" | "package" | "depth";

interface CveTableProps {
  vulnerabilities: VulnerabilityRecord[];
  latestPatchByCve: Record<string, PatchRecord>;
  patchingCveId: string | null;
  onTriggerPatch: (vulnerability: VulnerabilityRecord) => void;
  onOpenPatch: (patchId: string) => void;
}

export function CveTable({ vulnerabilities, latestPatchByCve, patchingCveId, onTriggerPatch, onOpenPatch }: CveTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>("severity");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");

  const sorted = useMemo(() => {
    const copy = [...vulnerabilities];
    copy.sort((a, b) => {
      if (a.known_exploited !== b.known_exploited) return a.known_exploited ? -1 : 1;
      let comparison = 0;
      if (sortKey === "severity") {
        comparison = SEVERITY_ORDER.indexOf(a.severity) - SEVERITY_ORDER.indexOf(b.severity);
      } else if (sortKey === "package") {
        comparison = a.package.localeCompare(b.package);
      } else {
        comparison = a.depth - b.depth;
      }
      return sortDir === "asc" ? comparison : -comparison;
    });
    return copy;
  }, [vulnerabilities, sortKey, sortDir]);

  function toggleSort(key: SortKey) {
    if (key === sortKey) {
      setSortDir((dir) => (dir === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  }

  if (vulnerabilities.length === 0) {
    return (
      <div className="flex h-full min-h-[300px] flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border text-center">
        <p className="font-mono text-sm text-inkDim">No findings</p>
        <p className="max-w-sm text-sm text-inkFaint">Run a scan to populate CVE findings across the dependency tree.</p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-lg border border-border">
      <div className="overflow-x-auto pg-scroll-thin">
        <table className="w-full min-w-[880px] border-collapse text-left">
          <thead>
            <tr className="border-b border-border bg-surface2">
              <SortableHeader label="Severity" sortKey="severity" active={sortKey} dir={sortDir} onClick={toggleSort} />
              <th className="px-4 py-3 font-mono text-[11px] uppercase tracking-wide text-inkDim">CVE</th>
              <SortableHeader label="Package" sortKey="package" active={sortKey} dir={sortDir} onClick={toggleSort} />
              <SortableHeader label="Depth" sortKey="depth" active={sortKey} dir={sortDir} onClick={toggleSort} />
              <th className="px-4 py-3 font-mono text-[11px] uppercase tracking-wide text-inkDim">Summary</th>
              <th className="px-4 py-3 font-mono text-[11px] uppercase tracking-wide text-inkDim">Fixed in</th>
              <th className="px-4 py-3 font-mono text-[11px] uppercase tracking-wide text-inkDim">Patch</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((vulnerability) => {
              const existingPatch = latestPatchByCve[vulnerability.id];
              const isPatching = patchingCveId === vulnerability.id;
              return (
                <tr key={`${vulnerability.id}-${vulnerability.node_id}`} className="border-b border-border/60 bg-surface hover:bg-surface2">
                  <td className="px-4 py-3">
                    <SeverityBadge severity={vulnerability.severity} />
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-ink">
                    <div>{vulnerability.id}</div>
                    {vulnerability.known_exploited && (
                      <span title={vulnerability.kev_required_action ?? "Listed in CISA's Known Exploited Vulnerabilities catalog"} className="mt-1 inline-flex rounded border border-critical/50 bg-critical/10 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-critical">
                        CISA KEV{vulnerability.kev_due_date ? ` · Due ${vulnerability.kev_due_date}` : ""}
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-inkDim">
                    {vulnerability.package}
                    <span className="text-inkFaint">@{vulnerability.version}</span>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-inkDim">{vulnerability.depth}</td>
                  <td className="max-w-xs px-4 py-3 text-xs text-inkDim">
                    <span className="line-clamp-2">{vulnerability.summary}</span>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-inkDim">
                    {vulnerability.fixed_versions.length > 0 ? vulnerability.fixed_versions.join(", ") : "—"}
                  </td>
                  <td className="px-4 py-3">
                    {existingPatch ? (
                      <button
                        onClick={() => onOpenPatch(existingPatch.patch_id)}
                        className="inline-flex"
                        title="View patch"
                      >
                        <PatchStatusBadge status={existingPatch.status} />
                      </button>
                    ) : (
                      <button
                        onClick={() => onTriggerPatch(vulnerability)}
                        disabled={isPatching}
                        className="inline-flex items-center gap-1.5 rounded border border-borderStrong px-2.5 py-1.5 font-mono text-[11px] uppercase tracking-wide text-ink transition hover:border-accent hover:text-accent disabled:cursor-not-allowed disabled:opacity-40"
                      >
                        <Wrench className="h-3.5 w-3.5" />
                        {isPatching ? "Generating" : "Patch"}
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function SortableHeader({
  label,
  sortKey,
  active,
  dir,
  onClick
}: {
  label: string;
  sortKey: SortKey;
  active: SortKey;
  dir: "asc" | "desc";
  onClick: (key: SortKey) => void;
}) {
  const isActive = active === sortKey;
  return (
    <th className="px-4 py-3">
      <button
        onClick={() => onClick(sortKey)}
        className="inline-flex items-center gap-1 font-mono text-[11px] uppercase tracking-wide text-inkDim hover:text-ink"
      >
        {label}
        {isActive ? dir === "asc" ? <ArrowUp className="h-3 w-3" /> : <ArrowDown className="h-3 w-3" /> : <ArrowUpDown className="h-3 w-3 opacity-40" />}
      </button>
    </th>
  );
}
