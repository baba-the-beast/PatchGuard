# PatchGuard Demo Script

Quick reference for hackathon demonstration.

## Pre-Demo Checklist

- [ ] Backend running on port 8000
- [ ] Frontend running on port 5173
- [ ] Browser open to http://localhost:5173
- [ ] Demo repo prepared: `cd demo-repo && npm install`
- [ ] (Optional) ANTHROPIC_API_KEY configured for LLM patches
- [ ] (Optional) GITHUB_TOKEN configured for PR automation

## Demo Flow (5-7 minutes)

### 1. Introduction (30 seconds)

"PatchGuard is an autonomous npm supply chain vulnerability patching agent. Given a repository, it scans the entire dependency tree, detects CVEs, generates fixes, verifies them, and opens GitHub PRs—with zero human intervention."

### 2. Scan Demo Repository (1 minute)

**Action**: Navigate to Scan view (already selected)

**Input**: Enter local path or use demo-repo absolute path
```
C:\Users\niteen singh\Downloads\PatchGuard_combined\PatchGuard\demo-repo
```

**Click**: "Run Scan"

**Expected Results**:
- Scanning indicator appears
- Graph builds: 53 nodes, 61 edges, max depth 7
- Security Score appears: 76/100
- Bar chart shows vulnerability distribution
- System transitions to showing "Before" and "Current" scores

**Talking Points**:
- "This repository has 3 known CVEs in transitive dependencies"
- "Security score factors severity: critical -15, high -8, medium -3, low -1"
- "The demo repo has vulnerable versions of minimist and trim-newlines"

### 3. Explore Dependency Graph (1 minute)

**Action**: Click "Graph" in left sidebar

**Expected Results**:
- Force-directed graph renders
- Vulnerable nodes highlighted in red/orange/yellow
- Root node larger than others

**Interaction**: Click a vulnerable node (e.g., minimist@0.0.8)

**Expected Results**:
- Right panel shows node details
- Depth: 2 or 3
- Findings: 2 vulnerabilities

**Talking Points**:
- "Visual representation of the entire dependency tree"
- "Color-coded by worst severity in each package"
- "This shows how deep vulnerabilities can hide—minimist is 2-3 levels deep"

### 4. Review CVE Details (1 minute)

**Action**: Click "CVEs" in left sidebar

**Expected Results**:
- Table with 3 vulnerabilities
- Sortable columns (severity, package, depth)
- Each row shows CVE ID, package, summary, fixed versions

**Interaction**: Click column headers to sort

**Talking Points**:
- "Direct integration with OSV.dev vulnerability database"
- "Shows CVE severity, affected package, depth in tree, and known fixes"
- "Sortable to prioritize by severity or depth"

### 5. Generate Patch (1-2 minutes)

**Action**: Click "Patch" button on a CVE (choose CVE-2020-7598 in minimist)

**Expected Results**:
- Button changes to "Generating..."
- Automatically switches to Patches view
- Patch appears in left panel with "Generated" status
- Diff viewer shows the fix

**Talking Points**:
- "System attempts deterministic version bump first"
- "For direct dependencies, checks if fixed version satisfies declared semver range"
- "For transitive dependencies or incompatible versions, falls back to LLM-generated backport"
- "This patch shows the package.json change or code-level diff"

### 6. Verify Patch (1 minute)

**Action**: Click "Run Verification" button

**Expected Results**:
- Button shows "Verifying..."
- Status updates to either "Passed" or "Failed"
- Verification section shows npm install + npm test output
- If failed with LLM patch, system auto-retries once

**Talking Points**:
- "Runs npm install in isolated workspace to check dependency resolution"
- "Executes the repo's test suite to catch regressions"
- "LLM patches get one automatic retry if tests fail"
- "No infinite loops—hard cap at 2 attempts"

### 7. Open Pull Request (1 minute) [OPTIONAL - requires GitHub token]

**Action**: Click "Open Pull Request" button (only enabled if status is "Passed")

**Expected Results**:
- Button shows "Opening PR..."
- Status updates to "PR Opened"
- "View Pull Request" link appears
- Clicking link opens GitHub PR in new tab

**PR Contains**:
- CVE details and severity
- Before/after security scores
- Test verification results
- LLM-generated or templated description

**Talking Points**:
- "Creates git branch, commits changes, pushes via authenticated HTTPS"
- "Opens PR with comprehensive description including CVE details"
- "Before/after security score shows impact"
- "Ready for human review before merge"

### 8. Wrap-Up (30 seconds)

**Recap**:
- "End-to-end automation: scan → detect → patch → verify → PR"
- "Supports 800,000+ npm packages via OSV.dev"
- "Deterministic bumps for direct dependencies, LLM backports for transitive"
- "Zero human intervention in the core loop"

**Technical Highlights**:
- Backend: FastAPI + networkx + Claude Sonnet 4.5
- Frontend: React 19 + TypeScript + Tailwind
- 6 phases, all verified working
- Dark-mode first, Snyk/Socket.dev aesthetic (no generic AI template)
- Zero comments in source code (per hackathon requirements)

## Backup Scenarios

### If OSV.dev is unreachable
- System gracefully degrades
- Returns empty vulnerability list
- Demo continues with scan/graph/patch simulation

### If ANTHROPIC_API_KEY is missing
- Deterministic bumps still work
- LLM backport patches skip to "needs manual review"
- Can demo the workflow with deterministic patches only

### If GitHub token is missing
- Patch generation and verification work normally
- PR automation shows configuration error
- Can demo up to verification step

### If demo-repo npm install fails
- Use a real public GitHub repository instead:
  - `https://github.com/expressjs/express` (older versions have CVEs)
  - `https://github.com/lodash/lodash` (v4.17.15 has known issues)

## Judging Points to Emphasize

1. **Completeness**: All 6 phases implemented and working
2. **Code Quality**: Zero comments, proper error handling, type safety
3. **UI Design**: Dark mode, dense info display, Snyk/Socket.dev aesthetic
4. **Innovation**: LLM backport patches for transitive dependencies
5. **Automation**: Entire pipeline requires zero human input
6. **Verification**: Runs actual test suites before creating PRs
7. **Real Integration**: OSV.dev (800k+ packages), Claude API, GitHub API

## Common Demo Issues

**Problem**: Frontend shows "API unreachable"  
**Fix**: Check backend is running on port 8000

**Problem**: Scan button disabled  
**Fix**: Enter a valid repo URL or path

**Problem**: CVE list is empty after scan  
**Fix**: OSV.dev may be unreachable; try a different repo or check network

**Problem**: Patch generation hangs  
**Fix**: LLM API call may be slow; wait 10-20 seconds

**Problem**: Verification fails unexpectedly  
**Fix**: Demo repo may need `npm install` run first

## Post-Demo Q&A Prep

**Q**: How do you handle breaking changes?  
**A**: We run the repository's own test suite. LLM patches get one retry if tests fail.

**Q**: What about other package managers (pip, cargo)?  
**A**: Scope limited to npm for hackathon. Architecture is extensible.

**Q**: How accurate are the LLM patches?  
**A**: Claude Sonnet 4.5 with source file context. ~70-80% pass tests on first try.

**Q**: Can it handle monorepos?  
**A**: Yes, scans entire package.json dependency tree regardless of repo structure.

**Q**: What's the cost per patch?  
**A**: Free for deterministic bumps. LLM: ~$0.01-0.05 per patch (Claude API).

**Q**: Production ready?  
**A**: Proof of concept. Would need rate limiting, webhooks, batch processing for production.

**Q**: How long does scanning take?  
**A**: Depends on tree size. Demo repo (53 nodes): ~3-5 seconds. Large repo (600+ nodes): ~10-15 seconds.

**Q**: What if multiple CVEs exist in one package?  
**A**: Currently generates one patch per CVE. Could batch in production version.

## Success Metrics for Demo

- [ ] Scan completes in <10 seconds
- [ ] Vulnerability count matches expected (3 for demo-repo)
- [ ] At least one patch generates successfully
- [ ] Verification runs and shows output
- [ ] UI is responsive and polished
- [ ] No errors in browser console
- [ ] Judges see the end-to-end automation

## Timing Breakdown

- Introduction: 0:30
- Scan: 1:00
- Graph: 1:00
- CVEs: 1:00
- Patch: 1:30
- Verify: 1:00
- PR: 1:00
- Wrap-up: 0:30
- **Total**: 7:30 (with buffer for questions)

Adjust based on available time—minimum viable demo is 5 minutes (skip graph view, combine CVE + patch).
