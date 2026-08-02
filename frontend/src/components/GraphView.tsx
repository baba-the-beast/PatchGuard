import { useEffect, useMemo, useRef, useState } from "react";
import ForceGraph2D from "react-force-graph-2d";
import type { DependencyGraph, GraphNode, Severity } from "../api/types";
import { SEVERITY_HEX, SEVERITY_LABEL, SEVERITY_ORDER } from "../lib/severity";

interface GraphViewProps {
  graph: DependencyGraph | null;
}

interface RenderNode {
  id: string;
  name: string;
  version: string;
  depth: number;
  worstSeverity: Severity | null;
  vulnCount: number;
}

interface RenderLink {
  source: string;
  target: string;
}

const NEUTRAL_NODE_COLOR = "#3a4a5e";
const NEUTRAL_LINK_COLOR = "rgba(138, 156, 176, 0.25)";

function worstSeverityFor(node: GraphNode): Severity | null {
  if (node.vulnerabilities.length === 0) return null;
  for (const severity of SEVERITY_ORDER) {
    if (node.vulnerabilities.some((v) => v.severity === severity)) return severity;
  }
  return null;
}

export function GraphView({ graph }: GraphViewProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [selected, setSelected] = useState<RenderNode | null>(null);
  const [dimensions, setDimensions] = useState({ width: 800, height: 560 });

  const data = useMemo(() => {
    if (!graph) return { nodes: [] as RenderNode[], links: [] as RenderLink[] };
    const nodes: RenderNode[] = graph.nodes.map((node) => ({
      id: node.id,
      name: node.name,
      version: node.version,
      depth: node.depth,
      worstSeverity: worstSeverityFor(node),
      vulnCount: node.vulnerabilities.length
    }));
    const links: RenderLink[] = graph.edges.map((edge) => ({ source: edge.source, target: edge.target }));
    return { nodes, links };
  }, [graph]);

  function measure(node: HTMLDivElement | null) {
    containerRef.current = node;
    if (node) {
      const newWidth = node.clientWidth;
      const newHeight = node.clientHeight;
      setDimensions(prev => {
        if (prev.width === newWidth && prev.height === newHeight) return prev;
        return { width: newWidth, height: newHeight };
      });
    }
  }

  useEffect(() => {
    const node = containerRef.current;
    if (!node) return;
    const observer = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry) return;
      const newWidth = entry.contentRect.width;
      const newHeight = entry.contentRect.height;
      setDimensions(prev => {
        if (prev.width === newWidth && prev.height === newHeight) return prev;
        return { width: newWidth, height: newHeight };
      });
    });
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  if (!graph) {
    return <EmptyGraphState />;
  }

  return (
    <div className="flex h-full flex-col gap-4">
      <div className="flex flex-wrap items-center gap-4 rounded-lg border border-border bg-surface px-4 py-3">
        <span className="font-mono text-xs uppercase tracking-wide text-inkDim">Legend</span>
        {SEVERITY_ORDER.map((severity) => (
          <span key={severity} className="inline-flex items-center gap-1.5 font-mono text-xs text-inkDim">
            <span className="h-2 w-2 rounded-full" style={{ background: SEVERITY_HEX[severity] }} />
            {SEVERITY_LABEL[severity]}
          </span>
        ))}
        <span className="inline-flex items-center gap-1.5 font-mono text-xs text-inkDim">
          <span className="h-2 w-2 rounded-full" style={{ background: NEUTRAL_NODE_COLOR }} />
          Clean
        </span>
      </div>

      <div className="grid flex-1 grid-cols-1 gap-4 lg:grid-cols-4">
        <div
          ref={measure}
          className="relative overflow-hidden rounded-lg border border-border bg-surface lg:col-span-3"
          style={{ minHeight: 480 }}
        >
          <ForceGraph2D
            width={dimensions.width}
            height={dimensions.height}
            graphData={data}
            backgroundColor="#0b1017"
            nodeRelSize={4}
            nodeLabel={(node) => {
              const n = node as unknown as RenderNode;
              return `${n.name}@${n.version} · depth ${n.depth}${n.vulnCount > 0 ? ` · ${n.vulnCount} finding${n.vulnCount === 1 ? "" : "s"}` : ""}`;
            }}
            nodeColor={(node) => {
              const n = node as unknown as RenderNode;
              return n.worstSeverity ? SEVERITY_HEX[n.worstSeverity] : NEUTRAL_NODE_COLOR;
            }}
            nodeVal={(node) => {
              const n = node as unknown as RenderNode;
              return n.depth === 0 ? 10 : n.worstSeverity ? 6 : 3;
            }}
            linkColor={() => NEUTRAL_LINK_COLOR}
            linkDirectionalArrowLength={3}
            linkDirectionalArrowRelPos={1}
            linkWidth={1}
            onNodeClick={(node) => setSelected(node as unknown as RenderNode)}
            cooldownTicks={80}
          />
        </div>

        <div className="rounded-lg border border-border bg-surface p-5">
          <p className="font-mono text-xs uppercase tracking-wide text-inkDim">Node detail</p>
          {selected ? (
            <div className="mt-4 flex flex-col gap-3">
              <div>
                <p className="font-mono text-sm text-ink">{selected.name}</p>
                <p className="font-mono text-xs text-inkFaint">{selected.version}</p>
              </div>
              <div className="flex gap-4">
                <div>
                  <p className="font-mono text-[11px] uppercase text-inkFaint">Depth</p>
                  <p className="font-display text-lg text-ink">{selected.depth}</p>
                </div>
                <div>
                  <p className="font-mono text-[11px] uppercase text-inkFaint">Findings</p>
                  <p className="font-display text-lg text-ink">{selected.vulnCount}</p>
                </div>
              </div>
              {selected.worstSeverity && (
                <span
                  className="inline-flex w-fit items-center gap-1.5 rounded border px-2 py-1 font-mono text-[11px] uppercase tracking-wide"
                  style={{ borderColor: `${SEVERITY_HEX[selected.worstSeverity]}66`, color: SEVERITY_HEX[selected.worstSeverity] }}
                >
                  Worst: {SEVERITY_LABEL[selected.worstSeverity]}
                </span>
              )}
            </div>
          ) : (
            <p className="mt-4 text-sm text-inkDim">Click a node to inspect its depth and findings.</p>
          )}
        </div>
      </div>
    </div>
  );
}

function EmptyGraphState() {
  return (
    <div className="flex h-full min-h-[400px] flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border text-center">
      <p className="font-mono text-sm text-inkDim">No graph yet</p>
      <p className="max-w-sm text-sm text-inkFaint">Run a scan from the Scan view to render the dependency graph here.</p>
    </div>
  );
}
