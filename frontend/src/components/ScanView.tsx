import { FormEvent, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ScanSummary, VulnerabilityReport } from "../api/types";
import { ApiRequestError } from "../api/client";
import { SEVERITY_HEX, SEVERITY_LABEL, SEVERITY_ORDER, calculateSecurityScore, severityCounts } from "../lib/severity";
import { SecurityScoreRing } from "./SecurityScoreRing";
import { AlertTriangle, GitBranch, Loader2, Search } from "lucide-react";

interface ScanViewProps {
  scan: ScanSummary | null;
  report: VulnerabilityReport | null;
  scanning: boolean;
  scanError: string | null;
  onRunScan: (repoUrl: string) => void;
  patchedCveIds: Set<string>;
}

export function ScanView({ scan, report, scanning, scanError, onRunScan, patchedCveIds }: ScanViewProps) {
  const [repoUrl, setRepoUrl] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (repoUrl.trim().length === 0) return;
    onRunScan(repoUrl.trim());
  }

  const remainingVulnerabilities = report ? report.vulnerabilities.filter((v) => !patchedCveIds.has(v.id)) : [];
  const afterScore = report ? calculateSecurityScore(remainingVulnerabilities) : null;
  const counts = report ? severityCounts(remainingVulnerabilities) : null;
  const chartData = counts
    ? SEVERITY_ORDER.map((severity) => ({ severity, label: SEVERITY_LABEL[severity], count: counts[severity] }))
    : [];

  return (
    <div className="flex flex-col gap-8">
      <div className="rounded-lg border border-border bg-surface p-6 shadow-panel">
        <p className="font-mono text-xs uppercase tracking-wide text-inkDim">Target repository</p>
        <h2 className="mt-1 font-display text-xl font-semibold text-ink">Scan a software project</h2>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-inkDim">
          Provide a GitHub repository URL or a local path. PatchGuard automatically detects Maven, npm, and Python projects,
          resolves their dependencies, and cross-references every package against OSV.dev.
        </p>
        <form onSubmit={handleSubmit} className="mt-5 flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-inkFaint" />
            <input
              value={repoUrl}
              onChange={(event) => setRepoUrl(event.target.value)}
              placeholder="GitHub URL or local Maven / npm / Python project"
              className="w-full rounded border border-border bg-surface2 py-2.5 pl-9 pr-3 font-mono text-sm text-ink placeholder:text-inkFaint focus:border-accent focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={scanning || repoUrl.trim().length === 0}
            className="inline-flex items-center justify-center gap-2 rounded bg-accent px-5 py-2.5 font-mono text-sm font-medium uppercase tracking-wide text-base transition hover:bg-accent/90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {scanning ? <Loader2 className="h-4 w-4 animate-spin" /> : <GitBranch className="h-4 w-4" />}
            {scanning ? "Scanning" : "Run scan"}
          </button>
        </form>
        {scanError && (
          <div className="mt-4 flex items-start gap-2 rounded border border-critical/40 bg-critical/10 px-3 py-2.5 text-sm text-critical">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{scanError}</span>
          </div>
        )}
      </div>

      {scan && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="rounded-lg border border-border bg-surface p-6 shadow-panel lg:col-span-1">
            <p className="font-mono text-xs uppercase tracking-wide text-inkDim">Dependency graph</p>
            <dl className="mt-4 grid grid-cols-3 gap-4 lg:grid-cols-1">
              <Stat label="Nodes" value={scan.node_count} />
              <Stat label="Edges" value={scan.edge_count} />
              <Stat label="Max depth" value={scan.max_depth} />
            </dl>
            <p className="mt-5 truncate font-mono text-xs text-inkFaint" title={scan.repo_url}>
              {scan.repo_url}
            </p>
            <p className="mt-2 font-mono text-xs uppercase tracking-wide text-accent">{scan.ecosystem}</p>
          </div>

          <div className="rounded-lg border border-border bg-surface p-6 shadow-panel lg:col-span-2">
            {report ? (
              <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex flex-wrap items-center gap-8">
                  <ScoreLabel label="Before" score={report.score} />
                  <SecurityScoreRing score={afterScore ?? report.score} counts={counts!} size={168} label="Current" />
                </div>
              </div>
            ) : (
              <div className="flex h-full items-center gap-2 text-sm text-inkDim">
                <Loader2 className="h-4 w-4 animate-spin" />
                Fetching vulnerability intelligence from OSV.dev
              </div>
            )}
          </div>
        </div>
      )}

      {report && report.lookup_failures.length > 0 && (
        <div className="flex items-start gap-2 rounded border border-medium/40 bg-medium/10 px-4 py-3 text-sm text-medium">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            OSV lookup failed for {report.lookup_failures.length} package
            {report.lookup_failures.length === 1 ? "" : "s"}; results below reflect only the packages that
            resolved successfully.
          </span>
        </div>
      )}

      {report && (
        <div className="rounded-lg border border-border bg-surface p-6 shadow-panel">
          <p className="font-mono text-xs uppercase tracking-wide text-inkDim">Findings by severity</p>
          <div className="mt-4 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 4, right: 8, bottom: 0, left: -12 }}>
                <CartesianGrid vertical={false} stroke="#1c2734" />
                <XAxis
                  dataKey="label"
                  tick={{ fill: "#8ea0b8", fontSize: 12, fontFamily: "IBM Plex Mono" }}
                  axisLine={{ stroke: "#1c2734" }}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fill: "#8ea0b8", fontSize: 12, fontFamily: "IBM Plex Mono" }}
                  axisLine={false}
                  tickLine={false}
                  width={28}
                />
                <Tooltip
                  cursor={{ fill: "rgba(125,211,252,0.06)" }}
                  contentStyle={{
                    background: "#0f151f",
                    border: "1px solid #1c2734",
                    borderRadius: 6,
                    fontFamily: "IBM Plex Mono",
                    fontSize: 12
                  }}
                  labelStyle={{ color: "#e6edf3" }}
                />
                <Bar dataKey="count" radius={[3, 3, 0, 0]}>
                  {chartData.map((entry) => (
                    <Cell key={entry.severity} fill={SEVERITY_HEX[entry.severity]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <dt className="font-mono text-[11px] uppercase tracking-wide text-inkFaint">{label}</dt>
      <dd className="mt-1 font-display text-2xl font-semibold text-ink">{value}</dd>
    </div>
  );
}

function ScoreLabel({ label, score }: { label: string; score: number }) {
  return (
    <div className="flex flex-col">
      <span className="font-mono text-xs uppercase tracking-wide text-inkDim">{label}</span>
      <span className="font-display text-3xl font-semibold text-inkFaint">{score}</span>
    </div>
  );
}

export function describeScanError(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message;
  if (error instanceof Error) return error.message;
  return "An unexpected error occurred.";
}
