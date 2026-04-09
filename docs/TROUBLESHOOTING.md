# HMLR Multi-Model Integration Troubleshooting Guide

This guide helps you diagnose and fix common issues when using HMLR with OpenRouter, Ollama, or OpenAI.

---

## Quick Diagnostics

### Is everything configured correctly?

Run this quick check:

```bash
# 1. Check Python environment
python3 --version  # Should be 3.10+

# 2. Check dependencies
uv pip list | grep -E "openai|sentence-transformers|torch"

# 3. Check environment variables
cat .env | grep -E "OPENAI_|HMLR_"

# 4. Test API connectivity
curl -H "Authorization: Bearer $OPENAI_API_KEY" $OPENAI_BASE_URL/models
```

---

## Common Issues & Solutions

### Issue 1: ModuleNotFoundError

**Error:**
```
ModuleNotFoundError: No module named 'sentence_transformers'
```

**Cause:** Dependencies not installed.

**Solution:**
```bash
# Install dependencies with uv
uv venv
uv pip install -r requirements.txt
```

**Verify:**
```bash
uv pip list | grep sentence-transformers
```

---

### Issue 2: NumPy Version Incompatibility

**Error:**
```
A module that was compiled using NumPy 1.x cannot be run in NumPy 2.3.5
RuntimeError: Failed to initialize NumPy: _ARRAY_API not found
```

**Cause:** NumPy 2.x incompatible with PyTorch/transformers.

**Solution:**
```bash
uv pip install "numpy<2"
```

**Verify:**
```bash
uv pip show numpy | grep Version
# Should show: Version: 1.26.4
```

**Permanent Fix:**
Ensure `requirements.txt` includes:
```txt
numpy<2
```

---

### Issue 3: Model Not Found (404)

**Error:**
```
⚠️ Chat completions endpoint returned 404:
{'error': {'message': 'No endpoints found for qwen/qwen-2.5-72b-instruct:free.'}}
```

**Cause:** Model name is incorrect or no longer available (common with free tier).

**Solution:**

1. **Check current available models:**
```bash
# For OpenRouter
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
  https://openrouter.ai/api/v1/models | \
  python3 -c "import json,sys; [print(m['id']) for m in json.load(sys.stdin)['data'] if m['pricing']['prompt']=='0']"
```

2. **Update `.env` with working model:**
```env
HMLR_MODEL_NAME=meta-llama/llama-3.3-70b-instruct:free
```

3. **Restart HMLR**

**Verified Working Models (as of Dec 2024):**
- `meta-llama/llama-3.3-70b-instruct:free` (best general purpose)
- `qwen/qwen3-coder:free` (coding tasks)
- `mistralai/devstral-2512:free` (development)
- `openai/gpt-oss-120b:free` (large model)

---

### Issue 4: Empty Responses

**Symptom:** API call succeeds but response is empty string.

**Example:**
```
✅ Query successful! (11.03s)
Response: ""
```

**Cause:** Model outputs only thinking tokens which are stripped.

**Solution:**

1. **Check if model is a reasoning variant (e.g., DeepSeek-R1):**
   - These models output `<think>...</think>` tags
   - HMLR strips these tags (by design)
   - If response is ALL thinking tokens, result is empty

2. **Switch to a standard model:**
```env
# Change this:
HMLR_GOVERNOR_MODEL=tngtech/deepseek-r1t2-chimera:free

# To this:
HMLR_GOVERNOR_MODEL=meta-llama/llama-3.3-70b-instruct:free
```

3. **Restart HMLR**

---

### Issue 5: Rate Limit Errors (429)

**Error:**
```
⚠️ Rate limit hit (429), retrying in 2.0s...
```

**Cause:** Too many requests to OpenRouter free tier.

**Symptoms:**
- Slow responses
- Repeated retry messages
- Eventually succeeds after backoff

**Solutions:**

**Short-term:**
- Wait 1-2 minutes between queries
- System auto-retries, just be patient

**Long-term:**
1. **Upgrade to paid OpenRouter plan** (if needed)
2. **Switch to Ollama** for unlimited local requests
3. **Cache responses** to reduce API calls

**Note:** This is expected behavior with free tiers. HMLR handles it gracefully.

---

### Issue 6: Ollama Not Running

**Error:**
```
❌ Failed to connect to http://localhost:11434
```

**Cause:** Ollama service not started.

**Solution:**

1. **Check if Ollama is installed:**
```bash
which ollama
# If not found, install: curl https://ollama.ai/install.sh | sh
```

2. **Start Ollama:**
```bash
ollama serve
# Should output: Ollama is running on http://localhost:11434
```

3. **Verify it's running:**
```bash
curl http://localhost:11434/api/tags
```

4. **Pull a model if needed:**
```bash
ollama pull qwen2.5
```

5. **Test configuration:**
```env
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
HMLR_MODEL_NAME=qwen2.5:latest
```

---

### Issue 7: Slow Performance with Ollama

**Symptom:** First query takes 20-30 seconds.

**Cause:** Normal - model is loading into memory.

**Expected Behavior:**
- **First query:** 20-30s (model load + inference)
- **Subsequent queries:** 3-10s (inference only)

**Solutions to Improve Speed:**

1. **Use a smaller model:**
```bash
# Faster models (less accurate):
ollama pull phi3:mini        # 2GB, very fast
ollama pull gemma3:4b        # 4GB, fast

# Balanced:
ollama pull qwen2.5:7b       # 7GB, good balance

# High quality (slower):
ollama pull qwen2.5:14b      # 14GB, slower but better
ollama pull llama3.1:8b      # 8GB, good quality
```

2. **Keep Ollama running continuously:**
   - Don't restart Ollama between queries
   - Model stays in memory after first load

3. **Upgrade hardware:**
   - More RAM → Can use larger models
   - Better CPU/GPU → Faster inference

**Performance Guide:**
| Model Size | RAM Needed | First Query | Avg Query | Quality |
|------------|-----------|-------------|-----------|---------|
| phi3:mini | 4GB | ~10s | 2-3s | Basic |
| qwen2.5:7b | 8GB | 20-30s | 5-7s | Good |
| llama3.1:8b | 12GB | 25-35s | 6-9s | Very Good |
| qwen2.5:14b | 16GB | 35-45s | 10-15s | Excellent |

---

### Issue 8: Invalid API Key

**Error:**
```
Error: Invalid authentication credentials
401 Unauthorized
```

**Cause:** API key is missing, incorrect, or expired.

**Solution:**

**For OpenRouter:**
1. Go to https://openrouter.ai/
2. Sign up or log in
3. Navigate to Settings → API Keys
4. Copy your key (starts with `sk-or-v1-`)
5. Update `.env`:
```env
OPENAI_API_KEY=sk-or-v1-YOUR_ACTUAL_KEY_HERE
```

**For OpenAI:**
1. Go to https://platform.openai.com/api-keys
2. Create or copy API key
3. Update `.env`:
```env
OPENAI_API_KEY=sk-YOUR_OPENAI_KEY_HERE
OPENAI_BASE_URL=https://api.openai.com/v1
```

**For Ollama:**
No API key needed! Use:
```env
OPENAI_API_KEY=ollama  # Can be any value
```

---

### Issue 9: Connection Timeout

**Error:**
```
Error: Connection timeout after 30s
```

**Causes:**
1. No internet connection (for OpenRouter/OpenAI)
2. Ollama not running (for local)
3. Firewall blocking requests
4. Model taking too long to respond

**Solutions:**

**Check internet:**
```bash
ping -c 3 google.com
```

**Check Ollama (if using local):**
```bash
curl http://localhost:11434/api/tags
```

**Check firewall:**
```bash
# macOS
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate

# Allow Ollama if blocked
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /usr/local/bin/ollama
```

**Increase timeout (if model is legitimately slow):**
Edit `external_api_client.py`:
```python
timeout=30  # Change to 60 or 90
```

---

### Issue 10: Dependencies Conflict

**Error:**
```
ERROR: pip's dependency resolver does not currently take into account...
```

**Cause:** Conflicting package versions.

**Solution:**

1. **Clean install:**
```bash
# Remove existing venv
rm -rf .venv

# Create fresh environment
uv venv
uv pip install -r requirements.txt
```

2. **If still failing, pin versions:**
Add to `requirements.txt`:
```txt
numpy==1.26.4
torch==2.2.2
transformers==4.57.3
sentence-transformers==5.1.2
```

3. **Re-install:**
```bash
uv pip install -r requirements.txt
```

---

## Provider-Specific Troubleshooting

### OpenRouter Issues

**Issue: Free Tier Model Unavailable**

Models come and go on free tier. Always check current availability:

```bash
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
  https://openrouter.ai/api/v1/models | \
  python3 -c "
import json, sys
data = json.load(sys.stdin)
free = [m for m in data['data'] if m['pricing']['prompt']=='0']
print(f'Free models: {len(free)}')
for m in free[:10]:
    print(f'  - {m[\"id\"]}')"
```

**Issue: Missing Headers**

OpenRouter free tier requires HTTP-Referer:

```env
HMLR_HTTP_REFERER=https://github.com/YOUR_USERNAME/YOUR_PROJECT
HMLR_X_TITLE=YOUR_PROJECT_NAME
```

**Issue: Rate Limiting**

Free tier has limits. Solutions:
1. Wait between requests (1-2 minutes)
2. Upgrade to paid tier
3. Switch to Ollama

---

### Ollama Issues

**Issue: Model Not Found**

```bash
# List installed models
ollama list

# Pull missing model
ollama pull qwen2.5
```

**Issue: Out of Memory**

Ollama tries to load model into RAM. If insufficient:

1. **Use smaller model:**
```bash
ollama pull phi3:mini  # Only 2GB
```

2. **Check available RAM:**
```bash
# macOS
sysctl hw.memsize | awk '{print $2/1024/1024/1024 "GB"}'

# Linux
free -h
```

3. **Close other applications**

**Issue: Port Already in Use**

If 11434 is busy:

```bash
# Find what's using the port
lsof -i :11434

# Kill it or change Ollama port
ollama serve --port 11435

# Update .env
OPENAI_BASE_URL=http://localhost:11435/v1
```

---

## Hardware Requirements

### Minimum

**For OpenRouter/OpenAI:**
- No local compute needed
- Just internet connection

**For Ollama:**
- **RAM:** 8GB minimum
- **Storage:** 10GB free space
- **CPU:** Modern multi-core processor

### Recommended

**For Best Ollama Performance:**
- **RAM:** 16GB+ (for larger models)
- **Storage:** 50GB SSD
- **CPU:** 8+ cores or Apple Silicon (M1/M2/M3)
- **GPU:** Optional but speeds up inference

**Model Size Guide:**
- 4GB RAM → phi3:mini, gemma3:4b
- 8GB RAM → qwen2.5:7b, llama3:latest
- 16GB RAM → qwen2.5:14b, llama3.1:8b
- 32GB+ RAM → Any model

---

## Testing Your Setup

### Quick Test Script

Create `test_setup.py`:

```python
#!/usr/bin/env python3
import os
from dotenv import load_dotenv
load_dotenv()

from core.external_api_client import ExternalAPIClient

print("=== HMLR Setup Test ===\n")

# Check environment
print("1. Environment Variables:")
print(f"   API Key: {os.getenv('OPENAI_API_KEY', 'NOT SET')[:20]}...")
print(f"   Base URL: {os.getenv('OPENAI_BASE_URL', 'NOT SET')}")
print(f"   Model: {os.getenv('HMLR_MODEL_NAME', 'NOT SET')}")
print()

# Test API client
print("2. Initializing API Client...")
try:
    client = ExternalAPIClient()
    print(f"   ✅ Client created")
    print(f"   Provider: {'OpenRouter' if client.is_openrouter else 'Ollama' if client.is_ollama else 'OpenAI'}")
    print()
except Exception as e:
    print(f"   ❌ Failed: {e}")
    exit(1)

# Test query
print("3. Testing Simple Query...")
try:
    response = client.query_external_api("What is 2+2? Reply with just the number.", max_tokens=10)
    print(f"   ✅ Query successful")
    print(f"   Response: {response.strip()}")
    print()
except Exception as e:
    print(f"   ❌ Failed: {e}")
    exit(1)

print("✅ ALL TESTS PASSED - Setup is working!")
```

Run it:
```bash
uv run python3 test_setup.py
```

---

## Getting Help

### Before Asking for Help

1. **Check this troubleshooting guide**
2. **Verify environment variables** in `.env`
3. **Test with the quick test script** above
4. **Check API provider status** (OpenRouter, OpenAI)
5. **Review logs** for specific error messages

### How to Report Issues

Include this information:

1. **Error message** (full traceback)
2. **Configuration** (sanitize API keys):
```bash
cat .env | grep -v "API_KEY"
```
3. **Python version:**
```bash
python3 --version
```
4. **Package versions:**
```bash
uv pip list | grep -E "openai|torch|transformers|sentence"
```
5. **Provider** (OpenRouter, Ollama, OpenAI)
6. **What you tried** to fix it

### Community Resources

- **HMLR Issues:** https://github.com/Dradebo/HMLR/issues
- **OpenRouter Discord:** https://discord.gg/openrouter
- **Ollama Discord:** https://discord.gg/ollama

---

## Frequently Asked Questions

### Can I use different providers for different components?

Not currently supported. All components use the same provider (OpenRouter, Ollama, or OpenAI).

**Workaround:** Run multiple HMLR instances with different `.env` files.

### Which provider should I use?

- **OpenRouter:** Best for most users (free, fast, no setup)
- **Ollama:** Best for privacy, offline use, unlimited queries
- **OpenAI:** Best for production (fastest, most reliable, costs money)

### How do I switch providers?

Just edit `.env`:

```bash
# Copy example for your provider
cp .env.example .env

# Edit with your settings
nano .env

# Restart HMLR
```

### Do I need an OpenAI API key to use Ollama?

No! With Ollama, set:
```env
OPENAI_API_KEY=ollama
```
The value doesn't matter, it just can't be empty.

### Can I run HMLR without internet?

Yes, with Ollama:
1. Install Ollama
2. Pull models while online: `ollama pull qwen2.5`
3. Disconnect from internet
4. HMLR works 100% offline

### How much does OpenRouter cost?

**Free tier:** $0, but with rate limits
**Paid tiers:** See https://openrouter.ai/pricing

Most users should start with free tier.

---

## Advanced Troubleshooting

### Enable Debug Logging

Add to `external_api_client.py`:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Inspect API Requests

Use a proxy to see HTTP traffic:

```bash
# Install mitmproxy
pip install mitmproxy

# Run proxy
mitmproxy -p 8080

# Configure HMLR to use proxy
export HTTP_PROXY=http://localhost:8080
export HTTPS_PROXY=http://localhost:8080

# Run HMLR
uv run python3 main.py
```

### Test API Directly

```bash
# OpenRouter
curl -X POST https://openrouter.ai/api/v1/chat/completions \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "meta-llama/llama-3.3-70b-instruct:free",
    "messages": [{"role": "user", "content": "Hello"}]
  }'

# Ollama
curl -X POST http://localhost:11434/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen2.5:latest",
    "messages": [{"role": "user", "content": "Hello"}]
  }'
```

---

**Last Updated:** December 10, 2024
**Version:** 1.0
**Tested With:** Python 3.12, HMLR master branch
