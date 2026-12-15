"""Rendered-contrast probe: measure actual text/background contrast of rendered pages.
WCAG ratio: (L1+0.05)/(L2+0.05), AA normal text needs 4.5, large text 3.0."""
import asyncio, json, sys
from playwright.async_api import async_playwright

JS = """
() => {
  function lum(rgb) {
    const f = c => { c /= 255; return c <= 0.03928 ? c/12.92 : Math.pow((c+0.055)/1.055, 2.4); };
    return 0.2126*f(rgb[0]) + 0.7152*f(rgb[1]) + 0.0722*f(rgb[2]);
  }
  function parseRGB(s) {
    const m = s.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)/);
    return m ? [+m[1], +m[2], +m[3]] : null;
  }
  function bgOf(el) {
    let e = el;
    while (e) {
      const bg = parseRGB(getComputedStyle(e).backgroundColor);
      const alpha = parseFloat((getComputedStyle(e).backgroundColor.match(/rgba?\\([^,]+,[^,]+,[^,]+,?\\s*([\\d.]*)\\)/) || [0,1])[1] || 1);
      if (bg && alpha > 0.5) return bg;
      e = e.parentElement;
    }
    return [255,255,255];
  }
  const out = [];
  const els = document.querySelectorAll('h1,h2,h3,p,a,li,span,td,th,button,div');
  const seen = new Set();
  for (const el of els) {
    if (!el.innerText || !el.innerText.trim() || el.children.length > 3) continue;
    const t = el.innerText.trim();
    if (t.length < 4 || seen.has(t.slice(0,40))) continue;
    seen.add(t.slice(0,40));
    const cs = getComputedStyle(el);
    const fg = parseRGB(cs.color);
    if (!fg) continue;
    const bg = bgOf(el);
    const r1 = lum(fg)+0.05, r2 = lum(bg)+0.05;
    const ratio = Math.max(r1,r2)/Math.min(r1,r2);
    const fs = parseFloat(cs.fontSize);
    const large = fs >= 24 || (fs >= 18.66 && (cs.fontWeight === 'bold' || parseInt(cs.fontWeight) >= 700));
    const need = large ? 3.0 : 4.5;
    out.push({text: t.slice(0,40), ratio: Math.round(ratio*100)/100, need, pass: ratio >= need, fs});
  }
  return out;
}
"""

async def measure(html_path):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1280, "height": 1600})
        await pg.goto(f"file://{html_path}")
        await pg.wait_for_timeout(800)
        rows = await pg.evaluate(JS)
        await b.close()
    if not rows: return {"error": "no text measured"}
    fails = [r for r in rows if not r["pass"]]
    return {
        "n_text": len(rows), "n_fail": len(fails),
        "pct_pass": round(100*(len(rows)-len(fails))/len(rows), 1),
        "worst": sorted(rows, key=lambda r: r["ratio"])[:4],
    }

async def main():
    paths = sys.argv[1:]
    out = {}
    for hp in paths:
        out[hp.split('/')[-1]] = await measure(hp)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    asyncio.run(main())
