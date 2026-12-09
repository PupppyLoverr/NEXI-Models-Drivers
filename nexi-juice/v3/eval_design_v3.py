"""Juice v3 eval harness: three-way controlled comparison on 10 NEW held-out briefs.
base (nexi-4-v4) vs juice-v2 vs juice-v3 — same prompt discipline per model type,
desktop + mobile screenshots, functional checks, category-tagged results.

Usage: eval_design_v3.py <base_gguf> <v2_gguf_or_NONE> <v3_gguf_or_NONE> <outdir>
"""
import sys, json, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "eval"))
sys.path.insert(0, str(Path(__file__).parent.parent))
from briefs_eval import EVAL_BRIEFS_V3
from rubric import score_page
from build_page import gen_html

def shot(html_path, png_path, width=1280):
    import subprocess, sys as _sys
    height = 1600 if width > 500 else 1400
    code = f"""
import asyncio
from playwright.async_api import async_playwright
async def eval_one_temp(brief, cat, mode, gguf, outdir, i, temp):
    try:
        html, raw = gen_e2e_page(brief, gguf, temp=temp)
        (outdir / f"raw_{mode}_{i}.txt").write_text(raw[:20000])
    except Exception as e:
        return {"error": str(e)[:200]}
    hp = outdir / f"page_{mode}_{i}.html"
    hp.write_text(html)
    scores = score_page(html)
    func = functional_checks(html)
    shot(str(hp), str(outdir / f"shot_{mode}_{i}_desktop.png"), width=1280)
    shot(str(hp), str(outdir / f"shot_{mode}_{i}_mobile.png"), width=390)
    return {"score": scores["total"], "checks": scores["checks"], "functional": func}

def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={{"width": {width}, "height": {height}}})
        await pg.goto("file://{html_path}")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path="{png_path}", full_page=False)
        await b.close()
asyncio.run(main())
"""
    subprocess.run([_sys.executable, "-c", code], check=False, capture_output=True)

V2_PROMPT = "Produce a design direction spec as JSON, then build the complete page implementing it.\n\nBRIEF: {brief}"

def functional_checks(html):
    """Beyond-craft checks: responsiveness signals, structure validity, interactivity."""
    checks = {}
    checks["has_media_query"] = bool(re.search(r"@media", html))
    checks["has_viewport_meta"] = bool(re.search(r'<meta[^>]*viewport', html, re.I))
    checks["has_flex_or_grid"] = bool(re.search(r"display\s*:\s*(flex|grid)", html))
    checks["html_closed"] = html.strip().endswith("</html>")
    checks["style_blocks"] = len(re.findall(r"<style", html))
    checks["external_assets"] = bool(re.search(r"fonts\.googleapis|<link[^>]*stylesheet|unsplash|placehold|via\.placeholder", html, re.I))
    words = len(re.sub(r"<[^>]+>|\s+", " ", re.sub(r"<style>.*?</style>", "", html, flags=re.S)).split())
    checks["word_count"] = words
    checks["sections"] = len(re.findall(r"<section|<header|<footer|<nav", html, re.I))
    return checks

def gen_e2e_page(brief, gguf, max_tokens=4096, temp=0.3):
    """End-to-end spec+page generation (juice v2/v3 models)."""
    from llama_cpp import Llama
    llm = Llama(model_path=gguf, n_ctx=8192, n_threads=7, verbose=False)
    r = llm.create_chat_completion([{"role": "user", "content": V2_PROMPT.format(brief=brief)}],
                                   temperature=temp, max_tokens=max_tokens)
    txt = r["choices"][0]["message"]["content"]
    del llm
    txt = re.sub(r"^\s*```(?:html)?\s*", "", txt)
    m = re.search(r"(<html.*</html>)", txt, re.S | re.I)
    if m: return m.group(1), txt
    m = re.search(r"(<html.*)", txt, re.S | re.I)
    if m: return m.group(1) + "\n</body></html>", txt
    return txt, txt

def eval_one(brief, cat, mode, gguf, outdir, i):
    try:
        if mode in ("v2", "v3"):
            html, raw = gen_e2e_page(brief, gguf)
            (outdir / f"raw_{mode}_{i}.txt").write_text(raw[:20000])
        else:
            html = gen_html(brief, None, gguf)
    except Exception as e:
        return {"error": str(e)[:200]}
    hp = outdir / f"page_{mode}_{i}.html"
    hp.write_text(html)
    scores = score_page(html)
    func = functional_checks(html)
    shot(str(hp), str(outdir / f"shot_{mode}_{i}_desktop.png"), width=1280)
    shot(str(hp), str(outdir / f"shot_{mode}_{i}_mobile.png"), width=390)
    return {"score": scores["total"], "checks": scores["checks"], "functional": func}

def eval_one_temp(brief, cat, mode, gguf, outdir, i, temp):
    try:
        html, raw = gen_e2e_page(brief, gguf, temp=temp)
        (outdir / f"raw_{mode}_{i}.txt").write_text(raw[:20000])
    except Exception as e:
        return {"error": str(e)[:200]}
    hp = outdir / f"page_{mode}_{i}.html"
    hp.write_text(html)
    scores = score_page(html)
    func = functional_checks(html)
    shot(str(hp), str(outdir / f"shot_{mode}_{i}_desktop.png"), width=1280)
    shot(str(hp), str(outdir / f"shot_{mode}_{i}_mobile.png"), width=390)
    return {"score": scores["total"], "checks": scores["checks"], "functional": func}

def main():
    base_gguf, v2_gguf, v3_gguf, outdir = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
    temp = float(sys.argv[5]) if len(sys.argv) > 5 else 0.3
    outdir.mkdir(parents=True, exist_ok=True)
    models = {}
    if base_gguf != "NONE": models["base"] = base_gguf
    if v2_gguf != "NONE": models["v2"] = v2_gguf
    if v3_gguf != "NONE": models["v3"] = v3_gguf
    results = []
    for i, item in enumerate(EVAL_BRIEFS_V3):
        brief, cat = item["brief"], item["cat"]
        row = {"brief": brief, "category": cat}
        for mode, gguf in models.items():
            print(f"  [{i+1}/{len(EVAL_BRIEFS_V3)}] {mode} generating...", flush=True)
            row[mode] = eval_one(brief, cat, mode, gguf, outdir, i) if mode == "base" else eval_one_temp(brief, cat, mode, gguf, outdir, i, temp)
        results.append(row)
        line = f"[{i+1}/{len(EVAL_BRIEFS_V3)}] {cat}/{brief[:30]}:"
        for mode in models:
            sc = row.get(mode, {}).get("score") if isinstance(row.get(mode), dict) else None
            line += f" {mode}={sc}"
        print(line, flush=True)
        json.dump(results, open(outdir / "eval_results_v3.json", "w"), indent=1)
    json.dump(results, open(outdir / "eval_results_v3.json", "w"), indent=1)
    print("\n=== AVERAGES ===", flush=True)
    for mode in models:
        sc = [r[mode]["score"] for r in results if isinstance(r.get(mode), dict) and "score" in r[mode]]
        if sc: print(f"{mode}: {sum(sc)/len(sc):.1f} (n={len(sc)})", flush=True)
    print("\n=== BY CATEGORY ===", flush=True)
    cats = sorted({r["category"] for r in results})
    for c in cats:
        line = f"{c}:"
        for mode in models:
            sc = [r[mode]["score"] for r in results if r["category"] == c and isinstance(r.get(mode), dict) and "score" in r[mode]]
            if sc: line += f" {mode}={sum(sc)/len(sc):.1f}"
        print(line, flush=True)

if __name__ == "__main__":
    main()
