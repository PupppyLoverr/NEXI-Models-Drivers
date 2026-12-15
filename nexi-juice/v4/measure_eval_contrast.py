"""Post-hoc contrast measurement for eval output dirs. Keeps the eval harness
itself unchanged (cross-round comparability) while adding the rendered-truth
layer the rubric lacks. Usage: python measure_eval_contrast.py <eval_dir> [arm]
"""
import sys, asyncio, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from contrast_probe import JS
from playwright.async_api import async_playwright

async def main():
    d = Path(sys.argv[1])
    arm = sys.argv[2] if len(sys.argv) > 2 else "v3"
    pages = sorted(d.glob(f"page_{arm}_*.html"), key=lambda p: int(p.stem.split("_")[-1]))
    if not pages:
        print("no pages found"); return
    out = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1280, "height": 1600})
        for hp in pages:
            await pg.goto(f"file://{hp.resolve()}")
            await pg.wait_for_timeout(450)
            rows = await pg.evaluate(JS)
            if not rows:
                out.append({"page": hp.name, "error": "no text"}); continue
            fails = [r for r in rows if not r["pass"]]
            out.append({"page": hp.name,
                        "pct_pass": round(100*(len(rows)-len(fails))/len(rows), 1),
                        "worst_ratio": min(r["ratio"] for r in rows)})
        await b.close()
    res = {"pages": out,
           "avg_pass": round(sum(r.get("pct_pass", 0) for r in out)/len(out), 1),
           "min_pass": min(r.get("pct_pass", 0) for r in out),
           "n_below_85": sum(1 for r in out if r.get("pct_pass", 100) < 85)}
    dest = d / f"contrast_{arm}.json"
    json.dump(res, open(dest, "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "pages"}))
    print("wrote", dest)

asyncio.run(main())
