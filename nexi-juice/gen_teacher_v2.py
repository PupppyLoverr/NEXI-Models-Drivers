"""Juice v2 teacher data: Inkling generates (spec, implementing HTML page) pairs.
End-to-end training: brief -> spec JSON + complete page with real inline CSS implementing the spec.
Usage: gen_teacher_v2.py <inkling_gguf>  -> writes nexi-juice/teacher_pairs_v2.jsonl
"""
import sys, json, re
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from gen_teacher_data import BRIEFS

EXAMPLE = """BRIEF: Neighborhood coffee roaster with weekly cupping sessions

SPEC:
{"concept": "The Quiet Desk — a warm, editorial page that feels like a well-set printed menu: generous margins, ink-on-paper contrast, one confident accent", "palette": ["#1A1410", "#E8DCC8", "#C97B4A", "#3D2E22"], "typography": {"display": "Georgia serif at 56px+ for headlines, tight tracking", "body": "Helvetica system stack 16-18px, 1.6 line height"}, "spacing": "8pt grid, section padding 96px, card gaps 24px", "copy_hooks": ["Roast dates printed on every bag", "Cupping every Saturday 9am"], "signature_elements": ["torn-paper edge divider", "roast-date stamp in mono type"], "anti_patterns": ["no gradients", "no stock-photo hero", "no lorem ipsum"]}

PAGE:
<html>
<head>
<style>
body { margin: 0; background: #E8DCC8; color: #1A1410; font-family: Helvetica, Arial, sans-serif; font-size: 17px; line-height: 1.6; }
h1 { font-family: Georgia, serif; font-size: 58px; letter-spacing: -1px; margin: 0 0 24px; line-height: 1.05; }
h2 { font-family: Georgia, serif; font-size: 34px; margin: 0 0 16px; }
.hero { padding: 96px 10vw; background: #1A1410; color: #E8DCC8; }
.hero h1 { color: #C97B4A; }
.hero p { max-width: 560px; font-size: 19px; }
.stamp { font-family: monospace; border: 2px solid #C97B4A; display: inline-block; padding: 4px 12px; margin-bottom: 24px; letter-spacing: 2px; }
.section { padding: 96px 10vw; }
.cards { display: flex; gap: 24px; margin-top: 48px; }
.card { flex: 1; background: #3D2E22; color: #E8DCC8; padding: 32px; border-radius: 4px; }
.card h3 { font-family: Georgia, serif; font-size: 22px; margin: 0 0 12px; color: #C97B4A; }
.footer { padding: 48px 10vw; font-family: monospace; font-size: 13px; border-top: 2px solid #1A1410; }
</style>
</head>
<body>
<section class="hero"><h1>Roasted Thursday. On your shelf Friday.</h1><p class="stamp">ROAST DATE: THIS WEEK</p><p>Every bag carries its roast date in mono type, because freshness is the whole point. Small lots, single origin, never more than nine days off the roaster.</p></section>
<section class="section"><h2>Saturday cupping, 9am sharp</h2><p>Bring nothing. We line up three roasts, two grind sizes, and one strong opinion. You leave knowing what you actually like, not what the bag told you to like.</p>
<div class="cards">
<div class="card"><h3>Single origin</h3><p>One farm, one lot, one harvest window. The label names the farmer because the farmer did the work.</p></div>
<div class="card"><h3>Nine-day rule</h3><p>If a bag sits longer than nine days it goes to the cupping table, never the shelf.</p></div>
<div class="card"><h3>Trade straight</h3><p>Pricing printed per kilo, farmgate and retail side by side. No mystery math.</p></div>
</div></section>
<footer class="footer">OPEN MON-SAT 7-4 — CUPPING SAT 9AM — ROAST DATES ON EVERY BAG</footer>
</body>
</html>

BRIEF: {brief}

SPEC:
"""

def extract_json(txt):
    for m in re.finditer(r"\{", txt):
        depth = 0
        for i in range(m.start(), len(txt)):
            if txt[i] == "{": depth += 1
            elif txt[i] == "}":
                depth -= 1
                if depth == 0:
                    try: return json.loads(txt[m.start():i+1]), i+1
                    except Exception: break
    return None, -1

def valid_spec(s):
    return (isinstance(s, dict) and len(s) >= 4 and s.get("concept") and len(str(s.get("concept"))) > 40
            and s.get("palette") and len([c for c in s["palette"] if re.match(r"^#[0-9a-fA-F]{6}$", str(c))]) >= 3)

def valid_page(html):
    if not html or "</html>" not in html: return False
    if "<style>" not in html or "css goes here" in html.lower(): return False
    css = re.search(r"<style>(.*?)</style>", html, re.S)
    if not css or len(css.group(1).strip()) < 300: return False
    text = re.sub(r"<[^>]+>|\\s+", " ", re.sub(r"<style>.*?</style>", "", html, flags=re.S))
    return len(text.split()) >= 60 and "fonts.googleapis" not in html and "<link" not in html

def main():
    gguf = sys.argv[1]
    from llama_cpp import Llama
    llm = Llama(model_path=gguf, n_ctx=8192, n_threads=7, verbose=False)
    rows = []
    for brief in BRIEFS:
        got = None
        for temp in (0.5, 0.7, 0.9):
            r = llm.create_completion(EXAMPLE.replace("{brief}", brief), temperature=temp, max_tokens=4500)
            txt = r["choices"][0]["text"]
            open(f"/tmp/v2_attempt_{len(rows)}_{temp}.txt", "w").write(txt)
            fin = r["choices"][0].get("finish_reason")
            spec, endpos = extract_json(txt)
            print(f"  attempt temp={temp} len={len(txt)} fin={fin} spec_ok={valid_spec(spec)}", flush=True)
            if not valid_spec(spec): continue
            pm = re.search(r"PAGE:\s*(<html.*?</html>)", txt[endpos:], re.S | re.I) or re.search(r"(<html.*?</html>)", txt[endpos:], re.S | re.I)
            print(f"  page_found={bool(pm)}", flush=True)
            if not pm: continue
            html = re.sub(r"\s*```(?:html)?", "", pm.group(1))
            print(f"  page_valid={valid_page(html)}", flush=True)
            if not valid_page(html): continue
            got = {"brief": brief, "spec": spec, "page": html, "temp": temp}
            break
        rows.append(got or {"brief": brief, "spec": None, "page": None})
        print(f"{len(rows)}/{len(BRIEFS)} {'OK' if got and got.get('spec') else 'FAIL'} {brief[:45]}", flush=True)
    out = __file__.rsplit("/", 1)[0] + "/teacher_pairs_v2.jsonl"
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    ok = sum(1 for r in rows if r.get("page"))
    print(f"wrote {out}: {ok}/{len(rows)} valid pairs")

if __name__ == "__main__":
    main()
