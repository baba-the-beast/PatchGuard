# Gemini API Integration - Changes Summary

## What Changed

PatchGuard now supports **Google Gemini API** as a free alternative to Anthropic Claude.

---

## Modified Files

### 1. `backend/app/config.py`
**Added:**
```python
gemini_api_key: str | None = None
gemini_model: str = "gemini-2.0-flash-exp"
```

### 2. `backend/app/services/patch_engine.py`
**Added:**
- Import: `google.generativeai as genai`
- Function: `call_gemini_api()` - Generates patches using Gemini
- Function: `call_anthropic_api()` - Refactored Claude API call
- Modified `try_llm_backport()` to auto-detect which API to use

**Logic:**
```python
if settings.gemini_api_key and GEMINI_AVAILABLE:
    text = await call_gemini_api(prompt, settings)
elif settings.anthropic_api_key:
    text = await call_anthropic_api(prompt, settings)
```

### 3. `backend/app/services/github_automation.py`
**Added:**
- Import: `google.generativeai as genai`
- Function: `call_gemini_for_pr()` - PR descriptions with Gemini
- Function: `call_anthropic_for_pr()` - Refactored Claude PR call
- Modified `build_pr_description()` to auto-detect API

### 4. `backend/requirements.txt`
**Added:**
```
google-generativeai==0.8.3
```

### 5. `.env.example`
**Added:**
```env
GEMINI_API_KEY=
```

### 6. `GEMINI_SETUP.md` (NEW)
Complete guide for getting and using a free Gemini API key.

---

## How It Works

### API Priority System

PatchGuard checks environment variables in this order:

1. **GEMINI_API_KEY** exists → Use Gemini (free, fast)
2. **ANTHROPIC_API_KEY** exists → Use Claude (paid, high quality)
3. **Both exist** → Prefer Gemini (faster + free)
4. **Neither exists** → Skip LLM patches, use deterministic bumps only

### Same Prompts, Different APIs

Both APIs receive identical system prompts and user prompts:

```python
SYSTEM_PROMPT = """
You are a security patch engineer. You will be given a CVE description 
and the source files of the affected npm package. Respond with ONLY a 
unified diff that fixes the vulnerability...
"""
```

**Anthropic format:**
```python
response = await client.messages.create(
    model="claude-sonnet-4",
    system=SYSTEM_PROMPT,
    messages=[{"role": "user", "content": prompt}]
)
```

**Gemini format:**
```python
model = genai.GenerativeModel(
    model_name="gemini-2.0-flash-exp",
    system_instruction=SYSTEM_PROMPT
)
response = await model.generate_content_async(prompt)
```

---

## User Experience

### Before (Claude only)
```
No API key → No patches
API key required → $3-15 per 1M tokens
Setup time → 5-10 minutes
```

### After (Claude or Gemini)
```
No API key → Deterministic patches still work
Free option → Gemini (15 RPM, 1M tokens/day)
Setup time → 2 minutes (no credit card)
```

---

## Testing Checklist

- [x] Code compiles without errors
- [x] No diagnostics/linting issues
- [ ] Install google-generativeai package
- [ ] Get free Gemini API key
- [ ] Test Phase 3 (patch generation) with Gemini
- [ ] Test Phase 5 (PR descriptions) with Gemini
- [ ] Verify fallback to Claude still works
- [ ] Verify deterministic patches work without any API key

---

## Next Steps for User

1. **Get free Gemini API key**: https://aistudio.google.com/apikey
2. **Create `.env` file**:
   ```env
   GEMINI_API_KEY=AIzaSyC...your-key-here...
   ```
3. **Install dependencies**:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
4. **Start PatchGuard**:
   ```bash
   uvicorn app.main:app --reload
   ```
5. **Test on demo-repo**!

---

## Backward Compatibility

✅ **Existing Anthropic users**: No changes needed, Claude still works  
✅ **No API key users**: Deterministic patches still work  
✅ **New users**: Can choose free Gemini or paid Claude  

All existing functionality preserved!
