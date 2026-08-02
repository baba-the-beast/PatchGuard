# Using PatchGuard with Free Gemini API

PatchGuard now supports **Google Gemini API** as an alternative to Anthropic Claude! Gemini offers a generous free tier perfect for testing.

## Why Gemini?

✅ **Free tier**: 15 requests per minute, 1 million tokens per day  
✅ **Fast model**: `gemini-2.0-flash-exp` is optimized for speed  
✅ **No credit card required** for getting started  
✅ **Same functionality**: All PatchGuard features work identically  

---

## Getting Your Free Gemini API Key

### Step 1: Get API Key

1. Visit: https://aistudio.google.com/apikey
2. Click **"Get API Key"** or **"Create API Key"**
3. Select **"Create API key in new project"** (or use existing project)
4. Copy your API key (starts with `AIza...`)

**Note**: No credit card required! The free tier is generous enough for extensive testing.

### Step 2: Configure PatchGuard

Create a `.env` file in the PatchGuard root directory:

```bash
# Option 1: Use Gemini (Free)
GEMINI_API_KEY=AIzaSyC...your-key-here...

# Option 2: Use Anthropic Claude (if you have it)
# ANTHROPIC_API_KEY=sk-ant-...

# GitHub PR automation (optional)
GITHUB_TOKEN=
GITHUB_REPO_OWNER=
GITHUB_REPO_NAME=

# Storage paths (defaults work fine)
PATCHGUARD_DATA_DIR=backend/data
PATCHGUARD_WORKSPACE_DIR=backend/workspaces
PATCHGUARD_ALLOW_LOCAL_REPOS=true
```

### Step 3: Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

The `google-generativeai` package is now included in requirements.txt.

---

## Running PatchGuard with Gemini

### Start Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux

pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Start Frontend

```bash
cd frontend
npm install --legacy-peer-deps
npm run dev
```

Open http://localhost:5173

---

## How It Works

PatchGuard automatically detects which API key you've configured:

1. **GEMINI_API_KEY** set → Uses Google Gemini API
2. **ANTHROPIC_API_KEY** set → Uses Anthropic Claude API
3. **Both set** → Prefers Gemini (faster and free)
4. **Neither set** → Deterministic patches only (no LLM backports)

### API Priority

```
if GEMINI_API_KEY exists:
    use Gemini (gemini-2.0-flash-exp)
elif ANTHROPIC_API_KEY exists:
    use Claude (claude-sonnet-4)
else:
    skip LLM patches (deterministic bumps still work)
```

---

## Model Comparison

| Feature | Gemini 2.0 Flash | Claude Sonnet 4 |
|---------|------------------|-----------------|
| **Cost** | Free (15 RPM) | $3/$15 per 1M tokens |
| **Speed** | Very fast | Fast |
| **Quality** | Excellent | Excellent |
| **Context** | 1M tokens | 200K tokens |
| **Best for** | Testing, demos | Production |

Both models produce high-quality security patches. Gemini is perfect for testing PatchGuard without spending money.

---

## Example .env File (Gemini)

```env
GEMINI_API_KEY=AIzaSyDExampleKey123456789abcdefghijklmnop
PATCHGUARD_ALLOW_LOCAL_REPOS=true
```

That's it! No GitHub token needed for local testing.

---

## Testing the Demo Repo

With Gemini configured, test PatchGuard on the included demo repo:

1. Start backend and frontend
2. In the UI, enter path: `C:\Users\niteen singh\Downloads\PatchGuard_combined\PatchGuard\demo-repo`
3. Click **"Run Scan"**
4. Click **"Patch"** on any CVE
5. Click **"Run Verification"**

Gemini will generate the patch code!

---

## Troubleshooting

### "google-generativeai package not installed"

```bash
pip install google-generativeai==0.8.3
```

### "API key not valid"

- Verify your key starts with `AIza`
- Check you copied the entire key (no spaces)
- Ensure API key is enabled at https://aistudio.google.com/apikey

### "Rate limit exceeded"

Free tier limits:
- 15 requests per minute
- 1 million tokens per day

Wait a minute and try again, or upgrade to paid tier.

---

## Switching Between APIs

You can have both API keys in your `.env` file:

```env
GEMINI_API_KEY=AIza...
ANTHROPIC_API_KEY=sk-ant-...
```

PatchGuard will use Gemini by default. To force Claude, comment out Gemini:

```env
# GEMINI_API_KEY=AIza...
ANTHROPIC_API_KEY=sk-ant-...
```

---

## Free Tier Limits

**Gemini Free Tier:**
- 15 requests per minute
- 1 million tokens per day
- 1,500 requests per day

**This is enough for:**
- ~50 patch generations per day
- ~20 full scan + patch + verify workflows
- Unlimited scans (Phase 1-2 don't use LLM)

Perfect for hackathon demos and testing!

---

## Ready to Run?

1. Get your free Gemini API key: https://aistudio.google.com/apikey
2. Create `.env` file with `GEMINI_API_KEY=...`
3. Install dependencies: `pip install -r backend/requirements.txt`
4. Start servers: `uvicorn app.main:app --reload` + `npm run dev`
5. Scan the demo-repo!

**No credit card. No cost. Full functionality.** 🚀
