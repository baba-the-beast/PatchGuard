import { useMemo, useState } from "react";
import { AlertTriangle, GitPullRequest, Network, ShieldAlert, Target, X } from "lucide-react";
import type { PatchRecord, ScanSummary, VulnerabilityReport, VulnerabilityRecord } from "./api/types";
import { ApiRequestError, createPatch, getVulnerabilities, openPullRequest, runScan, verifyPatch } from "./api/client";
import { ScanView } from "./components/ScanView";
import { GraphView } from "./components/GraphView";
import { CveTable } from "./components/CveTable";
import { PatchPanel } from "./components/PatchPanel";
import { SecurityScoreRing } from "./components/SecurityScoreRing";
import { calculateSecurityScore, severityCounts } from "./lib/severity";

type View = "scan" | "graph" | "cves" | "patches";

const NAV_ITEMS: { id: View; label: string; icon: typeof Target }[] = [
  { id: "scan", label: "Scan", icon: Target },
  { id: "graph", label: "Graph", icon: Network },
  { id: "cves", label: "CVEs", icon: ShieldAlert },
  { id: "patches", label: "Patches", icon: GitPullRequest }
];

function describeError(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message;
  if (error instanceof Error) return error.message;
  return "An unexpected error occurred.";
}

export default function App() {
  const [view, setView] = useState<View>("scan");
  const [scan, setScan] = useState<ScanSummary | null>(null);
  const [report, setReport] = useState<VulnerabilityReport | null>(null);
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState<string | null>(null);

  const [patches, setPatches] = useState<Record<string, PatchRecord>>({});
  const [selectedPatchId, setSelectedPatchId] = useState<string | null>(null);
  const [patchingCveId, setPatchingCveId] = useState<string | null>(null);
  const [verifyingPatchId, setVerifyingPatchId] = useState<string | null>(null);
  const [openingPrPatchId, setOpeningPrPatchId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const patchList = useMemo(
    () => Object.values(patches).sort((a, b) => a.cve_id.localeCompare(b.cve_id)),
    [patches]
  );

  const latestPatchByCve = useMemo(() => {
    const map: Record<string, PatchRecord> = {};
    for (const patch of patchList) {
      map[patch.cve_id] = patch;
    }
    return map;
  }, [patchList]);

  const patchedCveIds = useMemo(() => {
    const ids = new Set<string>();
    for (const patch of patchList) {
      if (patch.status === "passed") ids.add(patch.cve_id);
    }
    return ids;
  }, [patchList]);

  const topBarScore = useMemo(() => {
    if (!report) return null;
    const remaining = report.vulnerabilities.filter((v) => !patchedCveIds.has(v.id));
    return { score: calculateSecurityScore(remaining), counts: severityCounts(remaining) };
  }, [report, patchedCveIds]);

  async function handleRunScan(repoUrl: string) {
    setScanning(true);
    setScanError(null);
    setReport(null);
    setPatches({});
    setSelectedPatchId(null);
    try {
      const summary = await runScan(repoUrl);
      setScan(summary);
      const vulnerabilityReport = await getVulnerabilities(summary.scan_id);
      setReport(vulnerabilityReport);
    } catch (error) {
      setScanError(describeError(error));
      setScan(null);
    } finally {
      setScanning(false);
    }
  }

  async function handleTriggerPatch(vulnerability: VulnerabilityRecord) {
    if (!scan) return;
    setPatchingCveId(vulnerability.id);
    setActionError(null);
    try {
      const patch = await createPatch(scan.scan_id, vulnerability.id);
      setPatches((prev) => ({ ...prev, [patch.patch_id]: patch }));
      setSelectedPatchId(patch.patch_id);
      setView("patches");
    } catch (error) {
      setActionError(describeError(error));
    } finally {
      setPatchingCveId(null);
    }
  }

  async function handleVerifyPatch(patch: PatchRecord) {
    if (!scan) return;
    setVerifyingPatchId(patch.patch_id);
    setActionError(null);
    try {
      const verified = await verifyPatch(scan.scan_id, patch.patch_id);
      setPatches((prev) => ({ ...prev, [verified.patch_id]: verified }));
    } catch (error) {
      setActionError(describeError(error));
    } finally {
      setVerifyingPatchId(null);
    }
  }

  async function handleOpenPr(patch: PatchRecord) {
    if (!scan) return;
    setOpeningPrPatchId(patch.patch_id);
    setActionError(null);
    try {
      const updated = await openPullRequest(scan.scan_id, patch.patch_id);
      setPatches((prev) => ({ ...prev, [updated.patch_id]: updated }));
    } catch (error) {
      setActionError(describeError(error));
    } finally {
      setOpeningPrPatchId(null);
    }
  }

  function handleOpenPatch(patchId: string) {
    setSelectedPatchId(patchId);
    setView("patches");
  }

  return (
    <div className="flex h-screen bg-base text-ink">
      <aside className="flex w-[72px] shrink-0 flex-col items-center gap-1 border-r border-border bg-surface py-5">
        <div className="mb-4 h-8 w-8 rounded bg-accent/15 text-center font-display text-sm font-semibold leading-8 text-accent">
          PG
        </div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = view === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setView(item.id)}
              className={`flex w-14 flex-col items-center gap-1 rounded-lg py-2.5 transition ${
                active ? "bg-accent/10 text-accent" : "text-inkFaint hover:bg-surface2 hover:text-inkDim"
              }`}
            >
              <Icon className="h-5 w-5" />
              <span className="font-mono text-[10px] uppercase tracking-wide">{item.label}</span>
            </button>
          );
        })}
      </aside>

      <div className="flex flex-1 flex-col overflow-hidden">
        <header className="flex items-center justify-between border-b border-border bg-surface px-8 py-4">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-wide text-inkDim">Supply chain security</p>
            <h1 className="font-display text-lg font-semibold text-ink">PatchGuard</h1>
          </div>
          {scan && (
            <div className="flex items-center gap-6">
              <div className="hidden text-right sm:block">
                <p className="font-mono text-[11px] uppercase tracking-wide text-inkFaint">Scan</p>
                <p className="max-w-[280px] truncate font-mono text-xs text-inkDim">{scan.repo_url}</p>
              </div>
              {topBarScore && <SecurityScoreRing score={topBarScore.score} counts={topBarScore.counts} size={56} label="" />}
            </div>
          )}
        </header>

        {actionError && (
          <div className="flex items-center justify-between gap-3 border-b border-critical/30 bg-critical/10 px-8 py-2.5 text-sm text-critical">
            <span className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              {actionError}
            </span>
            <button onClick={() => setActionError(null)} aria-label="Dismiss error">
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        <main className="flex-1 overflow-y-auto px-8 py-8 pg-scroll-thin">
          {view === "scan" && (
            <ScanView
              scan={scan}
              report={report}
              scanning={scanning}
              scanError={scanError}
              onRunScan={handleRunScan}
              patchedCveIds={patchedCveIds}
            />
          )}
          {view === "graph" && <GraphView graph={scan?.graph ?? null} />}
          {view === "cves" && (
            <CveTable
              vulnerabilities={report?.vulnerabilities ?? []}
              latestPatchByCve={latestPatchByCve}
              patchingCveId={patchingCveId}
              onTriggerPatch={handleTriggerPatch}
              onOpenPatch={handleOpenPatch}
            />
          )}
          {view === "patches" && (
            <PatchPanel
              patches={patchList}
              selectedPatchId={selectedPatchId}
              onSelectPatch={setSelectedPatchId}
              onVerify={handleVerifyPatch}
              onOpenPr={handleOpenPr}
              verifyingPatchId={verifyingPatchId}
              openingPrPatchId={openingPrPatchId}
            />
          )}
        </main>
      </div>
    </div>
  );
}
