"""List OpenRouter models — free ones first, tool-calling capable flagged.

No API key needed (the model catalog is public).
Run:  python list_openrouter_models.py
"""

import httpx

resp = httpx.get("https://openrouter.ai/api/v1/models", timeout=30)
resp.raise_for_status()
models = resp.json()["data"]

free = []
for m in models:
    pricing = m.get("pricing", {})
    try:
        is_free = float(pricing.get("prompt", 1)) == 0 and float(
            pricing.get("completion", 1)
        ) == 0
    except (TypeError, ValueError):
        is_free = False
    if is_free:
        free.append(m)

print(f"{len(free)} free models on OpenRouter right now:\n")

for m in sorted(free, key=lambda x: x["id"]):
    supported = m.get("supported_parameters") or []
    tools_ok = "tools" in supported
    ctx = m.get("context_length") or "?"
    # We NEED tools — only tool-capable models can drive our agent.
    marker = "✅ tools" if tools_ok else "❌ no tools"
    print(f"  {marker}  ctx={ctx:>8}  {m['id']}")

print(
    "\nPick one with ✅, set it as OPENROUTER_MODEL in .env"
    " (append ':free' if shown — that requests the free variant)."
)
