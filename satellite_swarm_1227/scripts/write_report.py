#!/usr/bin/env python3
"""Use native $0 claude-opus-5-6 to synthesize the final refereed REPORT.md (0 em dashes)."""
import json
import pathlib
import subprocess

BASE = pathlib.Path(__file__).resolve().parent.parent
top6 = json.loads((BASE / "results/top6_refined.json").read_text())
novelty = json.loads((BASE / "results/novelty_check.json").read_text())
astra = json.loads((BASE / "referee/astra_verdict.json").read_text())

# Compact Astra summary for prompt
astra_compact = {
    "overall_verdict": astra["overall_verdict"],
    "scope": astra["scope"],
    "sites": {
        k: {
            "verdict": v["verdict"],
            "changed_km2": v["changed_km2"],
            "changed_acres": round(v["changed_acres"], 1),
            "delta_doy": v["delta_doy"],
            "mean_delta": round(v["mean_delta"], 4),
            "valid_xor": v["valid_xor"],
            "change_xor": v["change_xor"],
            "novelty": v["novelty"],
            "top_caveats": v["top_caveats"],
            "control_median_delta": v["tests"].get("control_median_delta", {}),
        }
        for k, v in astra["sites"].items()
    },
}

# Sum Opus 5.6 tokens from scouts so far
scout_tokens = {}
for p in sorted((BASE / "results").glob("scout_*_raw.json")):
    raw = json.loads(p.read_text())
    mu = raw.get("modelUsage", {}).get("claude-opus-5-6", {})
    for k in ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens", "thinkingTokens"):
        scout_tokens[k] = scout_tokens.get(k, 0) + int(mu.get(k, 0))

prompt = f"""Write a crisp, publication-grade, refereed open-science report in Markdown for `REPORT.md` (domain hub `rpinho/earth`).

STRICT RULES:
1. ZERO em dashes (never use an em dash; use colons, commas, parentheses, or hyphens instead).
2. Strictly NON-POLITICAL and measured in tone. No hype, no AI slop.
3. Honor the cross-lab adversarial red-team (`gpt-6.3-astra`, reasoning effort high) verbatim:
   - Overall verdict: `ACCEPT_WITH_CAVEATS`
   - 5 of 6 sites verified (`1 PASS`: Lake Abijatta; `4 PASS_WITH_CAVEAT`: La Pampa, Merian, Stargate Abilene, Salar de Llullaillaco (Ganfeng Lithium)).
   - 1 of 6 sites (`Lake Marmara`) was `REJECT`ed by Astra on the precise open-water loss framing because the 2026 dark center is a mix of emergent vegetation/marsh and shallow water; present it transparently in the table as `REJECT` (excluded from headline verified totals) with Astra's exact explanation!
   - Include Astra's pixel-for-pixel verification (`valid_xor = 0`, `change_xor = 0` on all 6 sites), BOA offset control-pixel check (no gross offset error across 0.49M-3.54M stable control pixels per site), and exact caveats (Merian 0.0513 km2 cloud-edge dot -> 10.6616 km2 clean; Llullaillaco closing restored 44 cloud + 88 snow px -> 11.6007 km2 clean; Stargate 2.78 km2 core + 0.42 km2 adjacent parcels; La Pampa +24d DOY offset and frame-edge truncation).
   - Be strictly honest about novelty: cite exact Wikipedia geosearch / title search and OSM counts, while noting Astra's finding that none of the 6 is completely unknown globally (e.g., Salar de Llullaillaco (Ganfeng Lithium) has 0 Wikipedia articles within 10 km and 0 OSM features, yet corporate press exists; Lake Abijatta has a 313-word Wikipedia stub that still frames it as shrinking even though our 2017-2026 Sentinel-2 imagery documents a +91.57 km2 / +128.7% expansion!).
4. Include:
   - Executive Summary (1 concise paragraph + key headline numbers)
   - Master Table of all 6 audited sites (Site, Category, Coordinates, Dates & Scene IDs, Exact km2 / Acres / NFL Fields, Primary Spectral Delta, Wikipedia/OSM Novelty, Astra Verdict, Visual Path)
   - Methodology & Radiometric Harmonization (Element 84 Earth Search Sentinel-2 L2A COGs, PB04+ `earthsearch:boa_offset_applied` catch that prevented double-subtracting `-0.1`, SCL cloud/shadow masking, morphological opening + connected-component filtering)
   - Site-by-Site Findings & Adversarial Audit Notes (all 6 sites)
   - Reproducibility & Compute Accounting (scripts, raw `.npz` hashes/paths, `$0.00` OpenRouter spend, native `claude-opus-5-6` scout tokens + `gpt-6.3-astra` red-team 102,687 tokens).

DATA:
TOP 6 METRICS:
{json.dumps(top6, indent=2)}

NOVELTY CHECK:
{json.dumps({k: novelty[k] for k in astra["sites"] if k in novelty}, indent=2)}

ASTRA RED-TEAM VERDICT:
{json.dumps(astra_compact, indent=2)}

OPUS 5.6 SCOUT TOKENS SO FAR:
{json.dumps(scout_tokens, indent=2)}

Output ONLY the Markdown text of REPORT.md (no wrapping code fences).
"""

cmd = [
    "claude", "-p",
    "--model", "claude-opus-5-6",
    "--output-format", "json",
    "--tools", "",
    "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
    "--setting-sources", "",
]
proc = subprocess.run(cmd, input=prompt, text=True, capture_output=True, timeout=240)
if proc.returncode != 0:
    raise SystemExit(f"claude failed: {proc.stderr[:500]}")
raw = json.loads(proc.stdout)
(BASE / "results/opus_report_raw.json").write_text(json.dumps(raw, indent=2))
md = raw["result"].replace(chr(8212), " - ")
(BASE / "REPORT.md").write_text(md)
print("Wrote REPORT.md, len=", len(md), "em_dashes=", md.count(chr(8212)))
print("modelUsage:", json.dumps(raw.get("modelUsage", {}), indent=2))
