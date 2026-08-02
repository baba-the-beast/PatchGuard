import type { Severity } from "../api/types";
import { SEVERITY_HEX, SEVERITY_ORDER, SCORE_BAND_HEX, scoreBand } from "../lib/severity";

interface SecurityScoreRingProps {
  score: number;
  counts: Record<Severity, number>;
  size?: number;
  label?: string;
}

export function SecurityScoreRing({ score, counts, size = 200, label = "Security score" }: SecurityScoreRingProps) {
  const strokeWidth = size * 0.07;
  const radius = size / 2 - strokeWidth;
  const circumference = 2 * Math.PI * radius;
  const total = SEVERITY_ORDER.reduce((sum, severity) => sum + counts[severity], 0);
  const band = scoreBand(score);
  const color = SCORE_BAND_HEX[band];
  const compact = label === "";
  const scoreFontSize = Math.round(Math.max(14, size * 0.26));

  let offset = 0;
  const segments = SEVERITY_ORDER.filter((severity) => counts[severity] > 0).map((severity) => {
    const fraction = total > 0 ? counts[severity] / total : 0;
    const length = fraction * circumference;
    const dashArray = `${length} ${circumference - length}`;
    const dashOffset = -offset;
    offset += length;
    return { severity, dashArray, dashOffset };
  });

  return (
    <div className="flex items-center gap-6">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="#141b26" strokeWidth={strokeWidth} />
        {total === 0 ? (
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={0}
          />
        ) : (
          segments.map((segment) => (
            <circle
              key={segment.severity}
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke={SEVERITY_HEX[segment.severity]}
              strokeWidth={strokeWidth}
              strokeDasharray={segment.dashArray}
              strokeDashoffset={segment.dashOffset}
              strokeLinecap="butt"
            />
          ))
        )}
      </svg>
      <div className="flex flex-col">
        {!compact && <span className="font-mono text-xs uppercase tracking-wide text-inkDim">{label}</span>}
        <span className="font-display font-semibold" style={{ color, fontSize: scoreFontSize, lineHeight: 1 }}>
          {score}
        </span>
        {!compact && (
          <span className="mt-1 font-mono text-xs text-inkFaint">
            {total} finding{total === 1 ? "" : "s"} across scan
          </span>
        )}
      </div>
    </div>
  );
}
