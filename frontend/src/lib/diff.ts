export interface ReconstructedDiff {
  oldText: string;
  newText: string;
  fileLabel: string | null;
}

export function reconstructDiff(unifiedDiff: string): ReconstructedDiff {
  const lines = unifiedDiff.split("\n");
  const oldLines: string[] = [];
  const newLines: string[] = [];
  let fileLabel: string | null = null;

  for (const line of lines) {
    if (line.startsWith("+++ ")) {
      const candidate = line.slice(4).trim();
      if (candidate && candidate !== "/dev/null") {
        fileLabel = candidate.replace(/^b\//, "");
      }
      continue;
    }
    if (line.startsWith("--- ") || line.startsWith("diff ") || line.startsWith("index ")) {
      continue;
    }
    if (line.startsWith("@@")) {
      continue;
    }
    if (line.startsWith("+")) {
      newLines.push(line.slice(1));
      continue;
    }
    if (line.startsWith("-")) {
      oldLines.push(line.slice(1));
      continue;
    }
    if (line.startsWith(" ")) {
      oldLines.push(line.slice(1));
      newLines.push(line.slice(1));
      continue;
    }
    if (line.length === 0) {
      continue;
    }
  }

  return {
    oldText: oldLines.join("\n"),
    newText: newLines.join("\n"),
    fileLabel
  };
}

export function versionSpecDiff(packageName: string, oldSpec: string | null, newSpec: string | null): ReconstructedDiff {
  return {
    oldText: `"${packageName}": "${oldSpec ?? "unknown"}"`,
    newText: `"${packageName}": "${newSpec ?? "unknown"}"`,
    fileLabel: "package.json"
  };
}
