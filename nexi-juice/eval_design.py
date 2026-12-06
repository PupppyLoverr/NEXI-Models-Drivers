"""End-to-end juice design eval.
For each eval brief: generate page WITHOUT spec (base) and WITH juice spec (juice),
score both with rubric.py, screenshot both with playwright, write comparison JSON+html report.
Usage: eval_design.py <juice_spec_mode|baseline_mode> <coding_gguf> <outdir> [--specs specs.json]
"""
import sys, json, subprocess, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "eval"))
from rubric import score_page

# HELD-OUT briefs — deliberately disjoint from the 20 training briefs in
# gen_teacher_data.py (no coffee/motion/Italian/analytics/ceramics overlap).
EVAL_BRIEFS = [
    "Landing page for a mobile app that teaches sight-reading to piano students with daily five-minute drills",
    "Homepage for a third-generation locksmith shop offering 24/7 emergency callouts",
    "Landing page for a cooperative grocery store that sources everything within 100 miles",
    "Portfolio site for a wedding photographer who shoots only film, no digital",
    "Booking page for a floating sauna moored on a city harbor, with winter plunge sessions",
]

def rubric_only(html):
    return score_page(html)

def shot(html_path, png_path):
    code = f"""
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={{"width": 1280, "height": 1600}})
        await pg.goto("file://{html_path}")
        await pg.wait_for_timeout(1200)
        await pg.screenshot(path="{png_path}", full_page=False)
        await b.close()
asyncio.run(main())
"""
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=60)
    return r.returncode == 0

def main():
    outdir = Path(sys.argv[3]); outdir.mkdir(parents=True, exist_ok=True)
    results = []
    specs = {}
    sp = outdir / "juice_specs.json"
    if sp.exists():
        specs = {s["brief"]: s["spec"] for s in json.load(open(sp))}
    sys.path.insert(0, str(Path(__file__).parent))
    from build_page import gen_html
    gguf = sys.argv[2]
    for brief in EVAL_BRIEFS:
        row = {"brief": brief}
        for mode in ("base", "juice"):
            spec = specs.get(brief) if mode == "juice" else None
            if mode == "juice" and spec is None:
                row["juice_skipped"] = "no spec"
                continue
            try:
                html = gen_html(brief, spec, gguf)
            except Exception as e:
                row[mode] = {"error": str(e)}
                continue
            hp = outdir / f"page_{mode}_{EVAL_BRIEFS.index(brief)}.html"
            hp.write_text(html)
            scores = rubric_only(html)
            png = outdir / f"shot_{mode}_{EVAL_BRIEFS.index(brief)}.png"
            shot(str(hp), str(png))
            row[mode] = {"score": scores["total"], "checks": scores["checks"], "html": str(hp), "png": str(png)}
        results.append(row)
        print(f"[{EVAL_BRIEFS.index(brief)+1}/{len(EVAL_BRIEFS)}] {brief[:40]}: base={row.get('base',{}).get('score')} juice={row.get('juice',{}).get('score')}", flush=True)
    json.dump(results, open(outdir / "eval_results.json", "w"), indent=1)
    base_avg = sum(r.get("base", {}).get("score", 0) for r in results) / len(results)
    juice_scores = [r.get("juice", {}).get("score") for r in results if isinstance(r.get("juice"), dict) and "score" in r.get("juice", {})]
    juice_avg = sum(juice_scores) / len(juice_scores) if juice_scores else 0
    print(f"AVERAGES: base={base_avg:.1f} juice={juice_avg:.1f} delta={juice_avg-base_avg:+.1f}")

if __name__ == "__main__":
    main()
