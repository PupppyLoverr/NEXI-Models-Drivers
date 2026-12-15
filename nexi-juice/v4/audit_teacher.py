import json, asyncio, re
from pathlib import Path
from playwright.async_api import async_playwright
import sys
sys.path.insert(0, '/home/ubuntu')
from contrast_probe import JS

async def measure_pg(pg, html_path):
    await pg.goto(f"file://{html_path}")
    await pg.wait_for_timeout(500)
    rows = await pg.evaluate(JS)
    if not rows: return {"error": "no-text"}
    fails = [r for r in rows if not r["pass"]]
    return {"n_text": len(rows), "n_fail": len(fails),
            "pct_pass": round(100*(len(rows)-len(fails))/len(rows), 1),
            "worst_ratio": min(r["ratio"] for r in rows)}

async def main():
    files = ['nexi-juice/v3/teacher_pairs_v3.jsonl', 'nexi-juice/v4/teacher_pairs_v4.jsonl', 'nexi-juice/v4/teacher_pairs_v4r3.jsonl']
    tmpdir = Path('/tmp/teach_audit'); tmpdir.mkdir(exist_ok=True)
    results = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1280, "height": 1600})
        for f in files:
            for i, line in enumerate(open(f)):
                row = json.loads(line)
                text = row.get('page') or row.get('output') or row.get('html') or ''
                if not text and 'messages' in row:
                    for m in row['messages']:
                        if m.get('role') == 'assistant': text = m.get('content', '')
                m = re.search(r'(<html.*</html>)', text, re.S | re.I)
                if not m:
                    results.append({'file': f.split('/')[-1], 'idx': i, 'error': 'no-html'})
                    continue
                hp = tmpdir / f"t_{len(results)}.html"
                hp.write_text(m.group(1))
                r = await measure_pg(pg, str(hp))
                r['file'] = f.split('/')[-1]; r['idx'] = i
                r['brief'] = (row.get('brief') or row.get('instruction') or '')[:50]
                results.append(r)
        await b.close()
    json.dump(results, open('/home/ubuntu/teacher_audit.json', 'w'), indent=1)
    ok = [r for r in results if 'pct_pass' in r]
    bad = [r for r in ok if r['pct_pass'] < 85]
    print(f"TOTAL: {len(results)} rows, {len(ok)} rendered, {len(bad)} below 85% contrast")
    for r in bad:
        print(f"  BAD {r['file']}[{r['idx']}]: {r['pct_pass']}% worst-ratio={r['worst_ratio']} {r.get('brief','')}")

asyncio.run(main())
