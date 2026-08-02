import type { Severity, VulnerabilityRecord } from "../api/types";

export const SEVERITY_ORDER: Severity[] = ["critical", "high", "medium", "low", "unknown"];

export const SEVERITY_PENALTIES: Record<Severity, number> = {
  critical: 15,
  high: 8,
  medium: 3,
  low: 1,
  unknown: 1
};

export const SEVERITY_LABEL: Record<Severity, string> = {
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
  unknown: "Unknown"
};

export const SEVERITY_HEX: Record<Severity, string> = {
  critical: "#f5455c",
  high: "#f97316",
  medium: "#f0c349",
  low: "#5b8ac9",
  unknown: "#6b7280"
};

export const SEVERITY_TEXT_CLASS: Record<Severity, string> = {
  critical: "text-critical",
  high: "text-high",
  medium: "text-medium",
  low: "text-low",
  unknown: "text-unknownSev"
};

export const SEVERITY_BG_CLASS: Record<Severity, string> = {
  critical: "bg-critical",
  high: "bg-high",
  medium: "bg-medium",
  low: "bg-low",
  unknown: "bg-unknownSev"
};

export function calculateSecurityScore(vulnerabilities: VulnerabilityRecord[]): number {
  const penalty = vulnerabilities.reduce((sum, vulnerability) => sum + SEVERITY_PENALTIES[vulnerability.severity], 0);
  return Math.max(0, 100 - penalty);
}

export function severityCounts(vulnerabilities: VulnerabilityRecord[]): Record<Severity, number> {
  const counts: Record<Severity, number> = { critical: 0, high: 0, medium: 0, low: 0, unknown: 0 };
  for (const vulnerability of vulnerabilities) {
    counts[vulnerability.severity] += 1;
  }
  return counts;
}

export function scoreBand(score: number): "good" | "fair" | "poor" {
  if (score >= 90) return "good";
  if (score >= 70) return "fair";
  return "poor";
}

export const SCORE_BAND_HEX: Record<"good" | "fair" | "poor", string> = {
  good: "#34d399",
  fair: "#f0c349",
  poor: "#f5455c"
};
