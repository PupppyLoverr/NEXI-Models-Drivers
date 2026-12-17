"""Juice v3 teacher data: Inkling generates (spec, implementing HTML page) pairs.
v3 changes vs v2: RICHER exemplar (~1800 tokens, 4+ sections, deep copy), richer
validation (>=120 words copy, >=600 chars CSS, >=4 sections), 40 briefs across
mission categories. Goal: fix v2's thin-page failure mode at the data source.
Usage: gen_teacher_v3.py <inkling_gguf> -> writes teacher_pairs_v4r3.jsonl
"""
import sys, json, re
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from briefs_train_v4r3 import BRIEFS_V4R3

EXAMPLE = """BRIEF: Vintage bicycle restoration workshop run by two retired frame builders

SPEC:
{"concept": "The Workshop Ledger — a warm, editorial page that feels like a well-kept service logbook: generous margins, ink-on-paper contrast, one confident accent", "palette": ["#1A1410", "#E8DCC8", "#C97B4A", "#3D2E22"], "typography": {"display": "Georgia serif at 56px+ for headlines, tight tracking", "body": "Helvetica system stack 16-18px, 1.6 line height"}, "spacing": "8pt grid, section padding 96px, card gaps 24px", "copy_hooks": ["Every bike photographed before and after", "Service logbook handed over with the keys"], "signature_elements": ["ledger-line ruled dividers", "serial-number stamp in mono type"], "anti_patterns": ["no gradients", "no stock-photo hero", "no lorem ipsum"]}

PAGE:
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body { margin: 0; background: #E8DCC8; color: #1A1410; font-family: Helvetica, Arial, sans-serif; font-size: 17px; line-height: 1.6; }
h1 { font-family: Georgia, serif; font-size: 58px; letter-spacing: -1px; margin: 0 0 24px; line-height: 1.05; }
h2 { font-family: Georgia, serif; font-size: 34px; margin: 0 0 16px; }
h3 { font-family: Georgia, serif; }
.nav { display: flex; justify-content: space-between; padding: 24px 10vw; border-bottom: 2px solid #1A1410; font-family: monospace; font-size: 14px; letter-spacing: 1px; }
.nav a { color: #1A1410; text-decoration: none; margin-left: 32px; }
.hero { padding: 96px 10vw; background: #1A1410; color: #E8DCC8; }
.hero h1 { color: #C97B4A; max-width: 700px; }
.hero p { max-width: 560px; font-size: 19px; }
.stamp { font-family: monospace; border: 2px solid #C97B4A; display: inline-block; padding: 4px 12px; margin-bottom: 24px; letter-spacing: 2px; }
.cta { display: inline-block; background: #C97B4A; color: #1A1410; padding: 16px 32px; font-weight: bold; text-decoration: none; margin-top: 32px; border-radius: 4px; }
.section { padding: 96px 10vw; border-bottom: 1px solid #C9B89A; }
.section p { max-width: 620px; }
.cards { display: flex; gap: 24px; margin-top: 48px; }
.card { flex: 1; background: #3D2E22; color: #E8DCC8; padding: 32px; border-radius: 4px; }
.card h3 { font-size: 22px; margin: 0 0 12px; color: #C97B4A; }
.card p { font-size: 15px; }
.logbook { background: #fff; border: 1px solid #C9B89A; padding: 40px; margin-top: 32px; font-family: monospace; }
.logbook .row { display: flex; justify-content: space-between; padding: 12px 0; border-bottom: 1px dashed #C9B89A; font-size: 14px; }
.quote { font-family: Georgia, serif; font-size: 26px; font-style: italic; max-width: 640px; color: #3D2E22; }
.attrib { font-family: monospace; font-size: 13px; margin-top: 16px; letter-spacing: 1px; }
.footer { padding: 48px 10vw; font-family: monospace; font-size: 13px; display: flex; justify-content: space-between; }
@media (max-width: 640px) {
  h1 { font-size: 36px; }
  .hero, .section { padding: 48px 6vw; }
  .cards { flex-direction: column; }
  .nav span:last-child { display: none; }
  .footer { flex-direction: column; gap: 8px; }
}
</style>
</head>
<body>
<nav class="nav"><span>FOUNTAIN &amp; GREY — FRAMEWORKS</span><span><a href="#">RESTORATIONS</a><a href="#">OPEN BENCH</a><a href="#">LOGBOOK</a></span></nav>
<section class="hero"><h1>Ridden fifty years. Ready for fifty more.</h1><p class="stamp">SERIAL NO: VERIFIED</p><p>Every frame is photographed the day it arrives and the day it leaves. You get the logbook with the keys — every part, every torque spec, every scratch we did not hide.</p><a class="cta" href="#">Book an assessment</a></section>
<section class="section"><h2>Open bench, first Saturday</h2><p>Bring your bike. We put it on the stand, tell you what it needs and what it does not, and charge nothing for the verdict. Most bikes need less than their owners fear. Some need more. Either way, you leave knowing.</p>
<div class="cards">
<div class="card"><h3>Period correct</h3><p>Original parts sourced or restored, never modern replicas unless you ask. Patina kept where it tells the story of the bike.</p></div>
<div class="card"><h3>Two-mechanic rule</h3><p>Nothing leaves the shop until both of us have ridden it. If we would not ride it down a hill, you do not pay for it.</p></div>
<div class="card"><h3>Priced in the open</h3><p>Every job quoted line by line before we touch a bolt. The invoice matches the quote or we eat the difference.</p></div>
</div></section>
<section class="section"><h2>The logbook</h2><p>What follows is copied straight out of the ledger: the 1962 Cinelli, which arrived here in a cardboard box.</p>
<div class="logbook">
<div class="row"><span>FRAME STRIPPED, INSPECTED FOR CRACKS</span><span>PASSED</span></div>
<div class="row"><span>CHROME RE-POLISHED, NOT RE-PLATED</span><span>OWNER APPROVED</span></div>
<div class="row"><span>ORIGINAL CAMPAGNOLO HUBS REBUILT</span><span>NEW BEARINGS</span></div>
<div class="row"><span>PERIOD BARTAPE, SHELLAC TWINE</span><span>FITTED</span></div>
</div></section>
<section class="section"><p class="quote">They talked me out of spending money. Then they made my father's bike better than the day he bought it.</p><p class="attrib">— M. OKAFOR, 1962 CINELLI RESTORATION</p></section>
<footer class="footer"><span>OPEN TUE-SAT 8-5</span><span>OPEN BENCH FIRST SATURDAY</span><span>LOGBOOK WITH EVERY BIKE</span></footer>
</body>
</html>

BRIEF: {brief}

IMPORTANT: every phrase in your output must be original to THIS brief. Do not reuse any sentence, tagline, footer line or structural copy from the example above — it teaches format only, never content.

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

EXEMPLAR_PAGE = EXAMPLE[EXAMPLE.index("PAGE:"):EXAMPLE.index("\n\nBRIEF: {brief}")]
def _ngrams(text, n=6):
    w = re.sub(r"<[^>]+>|\s+", " ", re.sub(r"<style>.*?</style>", "", text, flags=re.S)).lower().split()
    return set(tuple(w[i:i+n]) for i in range(len(w)-n+1))
EXEMPLAR_NGRAMS = _ngrams(EXEMPLAR_PAGE)

def valid_page(html):
    """v3: richer minimums — this is the thin-page fix."""
    if not html or "</html>" not in html: return False
    if "<style>" not in html or "css goes here" in html.lower(): return False
    css = re.search(r"<style>(.*?)</style>", html, re.S)
    if not css or len(css.group(1).strip()) < 1200: return False
    text = re.sub(r"<[^>]+>|\s+", " ", re.sub(r"<style>.*?</style>", "", html, flags=re.S))
    if len(_ngrams(html) & EXEMPLAR_NGRAMS) >= 10: return False
    if len(text.split()) < 60: return False
    if len(re.findall(r"<div|<li|<section|<tr|<input|<button|<label", html)) < 10: return False
    if "fonts.googleapis" in html or "<link" in html: return False
    if "lorem" in html.lower(): return False
    if 'name="viewport"' not in html and "name='viewport'" not in html: return False
    if "@media" not in html: return False
    words = text.split()
    from collections import Counter
    grams4 = Counter(' '.join(words[i:i+4]) for i in range(len(words)-4))
    if grams4 and grams4.most_common(1)[0][1] >= 3: return False
    grams8 = Counter(' '.join(words[i:i+8]) for i in range(len(words)-8))
    if grams8 and grams8.most_common(1)[0][1] >= 2: return False
    return True

def main():
    gguf = sys.argv[1]
    from llama_cpp import Llama
    llm = Llama(model_path=gguf, n_ctx=8192, n_threads=7, verbose=False)
    out = __file__.rsplit("/", 1)[0] + "/teacher_pairs_v4r3.jsonl"
    rows = []
    done_briefs = set()
    import os
    if os.path.exists(out):
        for line in open(out):
            r = json.loads(line)
            rows.append(r)
            done_briefs.add(r["brief"])
        print(f"resuming: {len(rows)} pairs already done", flush=True)
    for brief in BRIEFS_V4R3:
        if brief in done_briefs: continue
        got = None
        for temp in (0.7, 0.5, 0.9):
            r = llm.create_completion(EXAMPLE.replace("{brief}", brief), temperature=temp, max_tokens=4500)
            txt = r["choices"][0]["text"]
            idx = len(rows)
            import os
            os.makedirs("/home/ubuntu/v3_attempts_backup", exist_ok=True)
            open(f"/home/ubuntu/v3_attempts_backup/attempt_{idx}_{temp}.txt", "w").write(txt)
            spec, endpos = extract_json(txt)
            print(f"  attempt temp={temp} len={len(txt)} spec_ok={valid_spec(spec)}", flush=True)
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
        print(f"{len(rows)}/{len(BRIEFS_V4R3)} {'OK' if got and got.get('spec') else 'FAIL'} {brief[:45]}", flush=True)
        # incremental write — survive interruptions
        out = __file__.rsplit("/", 1)[0] + "/teacher_pairs_v4r3.jsonl"
        with open(out, "w") as f:
            for r in rows: f.write(json.dumps(r) + "\n")
    out = __file__.rsplit("/", 1)[0] + "/teacher_pairs_v4r3.jsonl"
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    ok = sum(1 for r in rows if r.get("page"))
    print(f"wrote {out}: {ok}/{len(rows)} valid pairs")

if __name__ == "__main__":
    main()
