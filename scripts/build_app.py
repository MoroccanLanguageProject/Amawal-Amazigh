"""Write docs/sw.js, which lets the site work as an installed app and without internet.
Run it after any change in docs/. GitHub does it by itself."""
import hashlib, json
from pathlib import Path

# ============== CONFIG ==============
ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
TEMPLATE = ROOT / "scripts" / "sw_template.js"
SKIP = {"sw.js", ".nojekyll", "img/banner.jpg", "img/icon.png", "img/icon-512.png", "img/icon-maskable-512.png"}   # not kept on the phone
SHELL = ["index.html", "app.js", "install.js", "style.css", "manifest.webmanifest", "fonts/NotoSansTifinagh-Regular.ttf",
         "img/banner.webp", "img/backdrop.jpg", "img/icon-180.png", "data/stats.json"]                        # saved at the first visit
# ====================================

files = {}
for f in sorted(DOCS.rglob("*")):
    p = f.relative_to(DOCS).as_posix()
    if f.is_file() and p not in SKIP and not p.startswith("voice/"):   # the voice is kept by voice-worker.js, after a first tap
        files[p] = hashlib.sha256(f.read_bytes()).hexdigest()[:16]
missing = [p for p in SHELL if p not in files]
if missing: raise SystemExit(f"missing files: {missing}")
text = TEMPLATE.read_text(encoding="utf8")
text = text.replace("/*FILES*/{}", json.dumps(files, indent=0)).replace("/*SHELL*/[]", json.dumps(SHELL))
(DOCS / "sw.js").write_text(text, encoding="utf8", newline="\n")
print(f"app: {len(files)} files, {sum((DOCS / p).stat().st_size for p in files) / 1e6:.1f} MB before compression")
