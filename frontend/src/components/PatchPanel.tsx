import ReactDiffViewer from "react-diff-viewer-continued";
import { ExternalLink, GitPullRequest, Loader2, PlayCircle } from "lucide-react";
import type { PatchRecord } from "../api/types";
import { PatchStatusBadge, PrStatusBadge } from "./Badges";
import { reconstructDiff, versionSpecDiff } from "../lib/diff";

interface PatchPanelProps {
  patches: PatchRecord[];
  selectedPatchId: string | null;
  onSelectPatch: (patchId: string) => void;
  onVerify: (patch: PatchRecord) => void;
  onOpenPr: (patch: PatchRecord) => void;
  verifyingPatchId: string | null;
  openingPrPatchId: string | null;
}

const diffTheme = {
  variables: {
    dark: {
      diffViewerBackground: "#0b1017",
      diffViewerColor: "#e6edf3",
      gutterBackground: "#0f151f",
      gutterBackgroundDark: "#0f151f",
      addedBackground: "rgba(52, 211, 153, 0.12)",
      addedColor: "#c7f9e5",
      removedBackground: "rgba(245, 69, 92, 0.12)",
      removedColor: "#fbd2d8",
      wordAddedBackground: "rgba(52, 211, 153, 0.28)",
      wordRemovedBackground: "rgba(245, 69, 92, 0.28)",
      codeFoldBackground: "#141b26",
      codeFoldGutterBackground: "#141b26",
      emptyLineBackground: "#0b1017",
      diffViewerTitleBackground: "#0f151f",
      diffViewerTitleColor: "#8ea0b8",
      diffViewerTitleBorderColor: "#1c2734"
    }
  },
  diffContainer: { fontFamily: "IBM Plex Mono, monospace", fontSize: "12px" }
};

export function PatchPanel({ patches, selectedPatchId, onSelectPatch, onVerify, onOpenPr, verifyingPatchId, openingPrPatchId }: PatchPanelProps) {
  const selected = patches.find((p) => p.patch_id === selectedPatchId) ?? null;

  if (patches.length === 0) {
    return (
      <div className="flex h-full min-h-[300px] flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border text-center">
        <p className="font-mono text-sm text-inkDim">No patches yet</p>
        <p className="max-w-sm text-sm text-inkFaint">Trigger a patch from the CVE table to generate a fix and see it here.</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-4">
      <div className="flex flex-col gap-2 lg:col-span-1">
        {patches.map((patch) => (
          <button
            key={patch.patch_id}
            onClick={() => onSelectPatch(patch.patch_id)}
            className={`rounded-lg border px-3 py-2.5 text-left transition ${
              patch.patch_id === selectedPatchId ? "border-accent bg-surface2" : "border-border bg-surface hover:border-borderStrong"
            }`}
          >
            <p className="font-mono text-xs text-ink">{patch.cve_id}</p>
            <p className="mt-0.5 truncate font-mono text-[11px] text-inkFaint">{patch.package}@{patch.version}</p>
            <div className="mt-2">
              <PatchStatusBadge status={patch.status} />
            </div>
          </button>
        ))}
      </div>

      <div className="lg:col-span-3">
        {selected ? <PatchDetail patch={selected} onVerify={onVerify} onOpenPr={onOpenPr} verifying={verifyingPatchId === selected.patch_id} openingPr={openingPrPatchId === selected.patch_id} /> : null}
      </div>
    </div>
  );
}

function PatchDetail({
  patch,
  onVerify,
  onOpenPr,
  verifying,
  openingPr
}: {
  patch: PatchRecord;
  onVerify: (patch: PatchRecord) => void;
  onOpenPr: (patch: PatchRecord) => void;
  verifying: boolean;
  openingPr: boolean;
}) {
  const diffSource = patch.diff
    ? reconstructDiff(patch.diff)
    : versionSpecDiff(patch.package, patch.old_version_spec, patch.new_version_spec);

  const canVerify = patch.status === "generated";
  const canOpenPr = patch.status === "passed" && patch.pr_status !== "opened";

  return (
    <div className="flex flex-col gap-4">
      <div className="rounded-lg border border-border bg-surface p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-inkDim">{patch.method === "deterministic_bump" ? "Direct dependency bump" : patch.method === "override_bump" ? "Transitive dependency override" : patch.method === "pypi_bump" ? "Python dependency bump" : patch.method === "maven_bump" ? "Maven dependency bump" : "LLM backport"}</p>
            <h3 className="mt-1 font-display text-lg font-semibold text-ink">
              {patch.cve_id} · {patch.package}@{patch.version}
            </h3>
            <p className="mt-1 font-mono text-xs text-inkFaint">Depth {patch.depth} · Attempt {patch.attempt}</p>
          </div>
          <div className="flex flex-col items-end gap-2">
            <PatchStatusBadge status={patch.status} />
            <PrStatusBadge status={patch.pr_status} />
          </div>
        </div>

        {patch.reason && (
          <p className="mt-4 rounded border border-medium/30 bg-medium/10 px-3 py-2 text-sm text-medium">{patch.reason}</p>
        )}

        <div className="mt-5 flex flex-wrap gap-3">
          <button
            onClick={() => onVerify(patch)}
            disabled={!canVerify || verifying}
            className="inline-flex items-center gap-2 rounded border border-borderStrong px-3 py-2 font-mono text-xs uppercase tracking-wide text-ink transition hover:border-accent hover:text-accent disabled:cursor-not-allowed disabled:opacity-40"
          >
            {verifying ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <PlayCircle className="h-3.5 w-3.5" />}
            {verifying ? "Verifying" : "Run verification"}
          </button>
          <button
            onClick={() => onOpenPr(patch)}
            disabled={!canOpenPr || openingPr}
            className="inline-flex items-center gap-2 rounded bg-accent px-3 py-2 font-mono text-xs font-medium uppercase tracking-wide text-base transition hover:bg-accent/90 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {openingPr ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <GitPullRequest className="h-3.5 w-3.5" />}
            {openingPr ? "Opening PR" : "Open pull request"}
          </button>
          {patch.pr_url && (
            <a
              href={patch.pr_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded border border-success/40 px-3 py-2 font-mono text-xs uppercase tracking-wide text-success transition hover:bg-success/10"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              View pull request
            </a>
          )}
        </div>
        {patch.pr_error && <p className="mt-3 rounded border border-critical/30 bg-critical/10 px-3 py-2 text-sm text-critical">{patch.pr_error}</p>}
      </div>

      <div className="overflow-hidden rounded-lg border border-border">
        <div className="border-b border-border bg-surface2 px-4 py-2 font-mono text-[11px] uppercase tracking-wide text-inkDim">
          {diffSource.fileLabel ?? "Patch diff"}
        </div>
        <div className="pg-scroll-thin max-h-[420px] overflow-auto">
          <ReactDiffViewer
            oldValue={diffSource.oldText}
            newValue={diffSource.newText}
            splitView={true}
            useDarkTheme={true}
            styles={diffTheme}
            leftTitle="Before"
            rightTitle="After"
          />
        </div>
      </div>

      {(patch.verification_command || patch.verification_stdout || patch.verification_stderr) && (
        <div className="rounded-lg border border-border bg-surface p-5">
          <p className="font-mono text-xs uppercase tracking-wide text-inkDim">Verification</p>
          {patch.verification_command && <p className="mt-2 font-mono text-xs text-inkDim">$ {patch.verification_command}</p>}
          {patch.verification_stdout && (
            <pre className="pg-scroll-thin mt-3 max-h-56 overflow-auto rounded border border-border bg-surface2 p-3 font-mono text-[11px] leading-relaxed text-inkDim">
              {patch.verification_stdout}
            </pre>
          )}
          {patch.verification_stderr && (
            <pre className="pg-scroll-thin mt-3 max-h-56 overflow-auto rounded border border-critical/30 bg-critical/5 p-3 font-mono text-[11px] leading-relaxed text-critical">
              {patch.verification_stderr}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
