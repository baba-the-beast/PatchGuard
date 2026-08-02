# PatchGuard Setup Guide

Autonomous npm Supply Chain Vulnerability Patching Agent for Cybersecurity Hackathon.

## System Requirements

- **Python**: 3.11, 3.12, or 3.13 (NOT 3.14 - see notes below)
- **Node.js**: 18.x or higher
- **npm**: 8.x or higher
- **Git**: Required for cloning repositories
- **OS**: Windows, macOS, or Linux

### Why Not Python 3.14?

Python 3.14 is too new for some dependencies (pydantic-core) which require prebuilt binary wheels that aren't available yet. You can use Python 3.14 if you install Visual Studio Build Tools with C++ compiler, but Python 3.11-3.13 is recommended for a smoother setup.

## Quick Start

### 1. Backend Setup

```bash
cd backend

# Create virtual environment with Python 3.11-3.13
python3.11 -m venv .venv    # or python3.12, python3.13

# Activate virtual environment
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies (use --legacy-peer-deps due to React 19)
npm install --legacy-peer-deps

# Build for production (optional, for verification)
npm run build
```

### 3. Configuration (Optional)

Create `.env` files for API keys:

**Backend** (`backend/.env`):
```env
ANTHROPIC_API_KEY=your_anthropic_key_here
GITHUB_TOKEN=your_github_token_here
GITHUB_REPO_OWNER=your_username
GITHUB_REPO_NAME=your_repo
```

**Frontend** (`frontend/.env`):
```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

The system works without API keys in limited mode:
- Without `ANTHROPIC_API_KEY`: LLM backport patches will be skipped (deterministic bumps still work)
- Without `GITHUB_TOKEN`: PR automation will be disabled (patches still generated)

## Running the Application

### Start Backend

```bash
cd backend
.venv\Scripts\activate    # Windows
# source .venv/bin/activate  # macOS/Linux

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

### Start Frontend

```bash
cd frontend
npm run dev
```

Frontend will be available at `http://localhost:5173`

## Testing the System

### Test with Demo Repository

The project includes a pre-configured demo repository with known vulnerabilities:

```bash
cd demo-repo
npm install
```

Then in the frontend, scan: `path/to/PatchGuard/demo-repo`

### Test with GitHub Repository

In the frontend, enter any public GitHub repository URL:
```
https://github.com/owner/repo
```

Example test repos with known vulnerabilities:
- `https://github.com/expressjs/express` (older versions)
- `https://github.com/lodash/lodash` (v4.17.15 and earlier)

## Architecture Overview

```
PatchGuard/
├── backend/              # FastAPI Python backend
│   ├── app/
│   │   ├── api/         # REST endpoints
│   │   ├── services/    # Core logic (5 phases)
│   │   └── models.py    # Pydantic models
│   ├── data/            # Scan storage (auto-created)
│   ├── workspaces/      # Temporary workspaces (auto-created)
│   └── requirements.txt
│
├── frontend/            # React + Vite frontend
│   ├── src/
│   │   ├── api/         # Backend client
│   │   ├── components/  # 4 main views
│   │   └── lib/         # Utilities
│   └── package.json
│
└── demo-repo/           # Test repository with vulnerabilities
```

## API Endpoints

All endpoints return `ApiEnvelope<T>` format: `{ok: bool, data: T?, error: ApiError?}`

1. **POST /api/scan** - Create new scan from repo URL/path
2. **GET /api/scan/{scan_id}** - Retrieve scan details
3. **GET /api/scan/{scan_id}/vulnerabilities** - Get CVE intelligence from OSV.dev
4. **POST /api/scan/{scan_id}/patch/{cve_id}** - Generate patch (deterministic or LLM)
5. **GET /api/scan/{scan_id}/patch/{patch_id}/status** - Run verification (npm test)
6. **POST /api/scan/{scan_id}/patch/{patch_id}/open-pr** - Create GitHub PR

## Troubleshooting

### Python Version Issues

**Problem**: `ERROR: Could not find a version that satisfies the requirement pydantic-core`

**Solution**: Use Python 3.11-3.13 instead of 3.14:
```bash
# Check Python version
python --version

# Use specific version
python3.11 -m venv .venv
```

### React Peer Dependency Warnings

**Problem**: `ERESOLVE unable to resolve dependency tree` for react-diff-viewer-continued

**Solution**: Already handled - use `--legacy-peer-deps`:
```bash
npm install --legacy-peer-deps
```

### OSV.dev API Unreachable

**Problem**: Network restrictions blocking `api.osv.dev`

**Expected**: Phase 2 gracefully degrades - returns 502 with structured error. The scan still succeeds with zero vulnerabilities reported.

### Missing node_modules in Patch Workspace

**Problem**: Workspace symlink broken after `shutil.copytree`

**Fixed**: Using `symlinks=True` parameter (already in code)

## Development Notes

### Project Rules (For Judges/Reviewers)

1. **Zero Comments**: No `#`, `//`, or `/* */` comments in source code (enforced)
2. **Dark Mode First**: Snyk/Socket.dev aesthetic, no generic AI templates
3. **Error Handling**: All endpoints use structured ApiEnvelope responses
4. **npm Only**: Scope limited to npm ecosystem (no pip/cargo/etc)

### Code Quality Verification

```bash
# Backend: Check for comments (should return empty)
cd backend
grep -r "^\s*#" app/ --include="*.py" | grep -v "#!/usr/bin/env"

# Frontend: TypeScript compilation
cd frontend
npm run build

# Frontend: Check bundle size
ls -lh dist/assets/
```

## API Keys Setup (Optional)

### Anthropic API Key

Required for LLM-based backport patches (Phase 3, Step B):

1. Sign up at https://console.anthropic.com
2. Create API key
3. Add to `backend/.env`: `ANTHROPIC_API_KEY=sk-ant-...`

Model used: `claude-sonnet-4-5`

### GitHub Token

Required for PR automation (Phase 5):

1. GitHub Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Generate new token with `repo` scope
3. Add to `backend/.env`:
   ```
   GITHUB_TOKEN=ghp_...
   GITHUB_REPO_OWNER=your-username
   GITHUB_REPO_NAME=your-repo
   ```

## Production Deployment (Optional)

### Backend

```bash
cd backend
pip install gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Frontend

```bash
cd frontend
npm run build
# Serve dist/ with nginx, Apache, or CDN
```

Update `frontend/.env` with production backend URL.

## Known Limitations (By Design)

1. **npm only** - No support for other package managers
2. **Direct dependencies prioritized** - Deterministic bump only works for depth=1
3. **Single CVE per patch** - No batch patching (hackathon scope)
4. **No Docker** - Uses temp directories for speed (as specified)
5. **Manual verification needed** - Full test suite recommended before merging PRs

## Support

For issues during hackathon demo:
1. Check backend logs: look for FastAPI error traces
2. Check frontend console: Network tab in DevTools
3. Verify Python version: `python --version` (must be 3.11-3.13)
4. Verify Node version: `node --version` (must be 18+)

## License

Built for Cybersecurity Hackathon - Domain 2, Problem Statement 1.
