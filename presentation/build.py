"""Rebuild slides.html (and CampusFind_Presentation.pdf if Chrome is found) from source/.

    python3 build.py
"""
import json, os, re, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "source")
BLOBS = {  # images uploaded to the online deck -> the same diagrams in ../uml
    "/_blob/687a15183070e77c430b7b2848d97cf7": "../uml/1_use_case.png",
    "/_blob/095bd2ec9b85a214ec614a61e7496d19": "../uml/2_activity_claim.png",
    "/_blob/515a4ee7e26fa91ccce6f1e0e2d5ed5f": "../uml/3_class.png",
    "/_blob/34be7c63b536373995021bae62950abe": "../uml/4_sequence_approve.png",
    "/_blob/2340abc56a375f2e4bbc4b78c9b26812": "../uml/5_architecture.png",
}

deck = json.load(open(os.path.join(SRC, "deck.json"), encoding="utf-8"))
css = open(os.path.join(SRC, "deck.css"), encoding="utf-8").read()
slides, notes = [], []
for i, sid in enumerate(deck["order"], 1):
    html = open(os.path.join(SRC, "slides", sid + ".html"), encoding="utf-8").read()
    for blob, path in BLOBS.items():
        html = html.replace(blob, path)
    m = re.search(r"<aside>(.*?)</aside>", html, re.S)
    notes.append(f'<div class="note"><b>Slide {i}</b> — {m.group(1).strip() if m else ""}</div>')
    slides.append(html)

page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{deck['title']}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300..700&family=Inter:wght@400;600&display=swap">
<style>
* {{ margin: 0 }}
html {{ background: #2b2f33 }}
body > section {{ width: 1920px; height: 1080px; overflow: hidden; position: relative; margin: 0 auto 40px; zoom: var(--z, 0.5) }}
aside {{ display: none }}
table {{ border-collapse: collapse }} th, td {{ padding: .35em .6em; text-align: left; border-bottom: 1px solid #0002 }}
x-icon {{ display: block }}
x-shape[kind="arrow-right"] {{ display: block; clip-path: polygon(0 30%, 60% 30%, 60% 0, 100% 50%, 60% 100%, 60% 70%, 0 70%) }}
.notes {{ max-width: 960px; margin: 40px auto; color: #dfe6ea; font: 18px/1.5 Inter, Arial, sans-serif }}
.notes h2 {{ color: #fff; margin-bottom: 16px }} .note {{ margin-bottom: 14px }}
@media print {{ html {{ background: none }} body > section {{ zoom: 1; margin: 0; page-break-after: always }} .notes {{ display: none }} @page {{ size: 1920px 1080px; margin: 0 }} }}
{css}
</style>
<script>addEventListener('resize', s); addEventListener('load', s); function s(){{ document.documentElement.style.setProperty('--z', Math.min(1, (innerWidth - 40) / 1920)) }}</script>
</head><body>
{''.join(slides)}
<div class="notes"><h2>Speaker notes</h2>{''.join(notes)}</div>
</body></html>"""
out = os.path.join(HERE, "slides.html")
open(out, "w", encoding="utf-8").write(page)
print(f"{len(slides)} slides -> slides.html")

chrome = next((c for c in [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chrome") or "",
] if c and os.path.exists(c)), None)
if chrome:
    pdf = os.path.join(HERE, "CampusFind_Presentation.pdf")
    subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=5000",
                    f"--print-to-pdf={pdf}", "file://" + out], capture_output=True)
    print("PDF ->", os.path.basename(pdf))
else:
    print("Chrome not found: open slides.html in a browser and print to PDF (landscape, no margins).")
