"""Read Ali Amaniss, Dictionnaire Tamazight-Français (2012), from its PDF into data/amaniss.json.

The PDF marks every part of an entry with its own colour and font, so the parser follows those.
Run:  python scripts/import_amaniss.py      (needs: pip install pymupdf)
"""
import collections, json, re, unicodedata
from pathlib import Path
import pymupdf

# ============================== CONFIG ==============================
ROOT = Path(__file__).resolve().parent.parent
PDF_FILE = ROOT / "sources_cache" / "amaniss.pdf"      # not stored in the repository
OUT_FILE = ROOT / "data" / "amaniss.json"
FIRST_PAGE = 17          # first and last PDF page of the dictionary itself (1 = cover)
LAST_PAGE = 626
MIDDLE_X = 297.5         # between the two columns
TOP_Y, BOTTOM_Y = 78, 742
MAX_EXAMPLES = 3         # examples kept for one word
# ====================================================================

BLUE, RED, GREEN, INDIGO, ORANGE = 0x1E90FF, 0xFF0000, 0x228B22, 0x4B0082, 0xFF8C00
TEAL, DARKRED, TAG, POEM, NOTE, REGION, FIRE = 0x008B8B, 0x8B0000, 0xD2691E, 0xFF00FF, 0x8A2BE2, 0x00BFFF, 0xB22222
SPELL = {"š": "c", "ġ": "ɣ", "ε": "ɛ", "ž": "j", "č": "č"}


def glyphs(page):
    """Glyphs in reading order: (char, colour, font, size, starts_line). Accents are merged into letters."""
    cols = ([], [])
    for b in page.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            if abs(l["dir"][1]) > 0.01: continue                         # slanted watermark
            for s in l["spans"]:
                for c in s["chars"]:
                    x, y = c["origin"]
                    if TOP_Y < y < BOTTOM_Y:
                        cols[x > MIDDLE_X].append([c["c"], s["color"], s["font"].split("+")[-1], s["size"], x, y, c["bbox"][2]])
    out = []
    for col in cols:
        # main baselines come from normal-size letters
        ys = collections.Counter(round(g[5], 1) for g in col if g[3] >= 7.9 and g[0].isalpha() and not g[2].startswith(("CMSS", "CMTI", "CMMI8", "CMMI6")))
        base = []
        for y in sorted(ys):
            if base and y - base[-1][0] < 5:
                if ys[y] > base[-1][1]: base[-1] = (y, ys[y])
            else: base.append((y, ys[y]))
        lines = collections.defaultdict(list)
        for g in col:
            if not base: continue
            y = min(base, key=lambda b: abs(b[0] - g[5]))[0]
            if abs(y - g[5]) < 7: lines[y].append(g)
        for y in sorted(lines):
            row = sorted((g for g in lines[y] if not (g[0] == " " and g[5] - y > 1.5)), key=lambda g: g[4])   # drop spaces set with a dot
            letters = [g for g in row if g[0].isalpha()]
            for g in [g for g in row if g[0] == "." and 1.5 < g[5] - y < 4.5]:          # dot below
                mid = (g[4] + g[6]) / 2
                near = min(letters, key=lambda k: abs((k[4] + k[6]) / 2 - mid), default=None)
                if near and abs((near[4] + near[6]) / 2 - mid) < 5 and near[0][0].lower() in "dhtszrj" + "l": near[0] += "\u0323"
                row.remove(g)
            for g in [g for g in row if g[0] == "˙"]:                                   # dot above
                near = min(letters, key=lambda k: abs((k[4] + k[6]) / 2 - (g[4] + g[6]) / 2), default=None)
                if near: near[0] += "\u0307"
                row.remove(g)
            first, prev = True, None
            for g in row:
                if prev and g[0] != " " and prev[0] != " " and g[4] - prev[6] > 1.6: out.append((" ", prev[1], prev[2], prev[3], False))
                out.append((unicodedata.normalize("NFC", g[0]), g[1], g[2], g[3], first)); first, prev = False, g
    return out


def clean(text):
    text = text.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("ﬀ", "ff").replace("ﬃ", "ffi").replace("ﬄ", "ffl")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text).replace("\n", " ")
    text = re.sub(r"\s+", " ", re.sub(r"\[\s*\]", " ", text))
    return re.sub(r"\s+([,.;)])", r"\1", text).strip(" .;:,–-")

def amz(text):
    text = re.sub("\\.(?=j)|(?<=j)[.\u0323]", "", clean(text).lower().replace("j\u0323", "j"))     # emphatic j has no letter of its own
    return unicodedata.normalize("NFC", "".join(SPELL.get(c, c) for c in unicodedata.normalize("NFC", text))).strip()


def main():
    pdf = pymupdf.open(PDF_FILE)
    entries, root, section, cur, mode = [], "", 0, None, None
    rootbuf, prefix, region, rootdone, bracket = "", "", "", True, False

    def put(key, ch): cur[key] = cur.get(key, "") + ch

    for number in range(FIRST_PAGE - 1, LAST_PAGE):
        for ch, colour, font, size, starts in glyphs(pdf[number]):
            nl = "\n" if starts else ""
            if colour == GREEN and font.startswith("EUSM") and size > 10:           # a new root
                if rootdone: rootbuf, rootdone, section, cur, mode = "", False, section + 1, None, None
                rootbuf += ch; root = rootbuf.strip(); continue
            if colour != GREEN: rootdone = True
            if colour == GREEN: continue
            if colour == INDIGO and font.startswith("CMSS"):                       # derivation prefix before the arrow
                prefix += ch.strip(); continue
            if colour == FIRE:
                if ch == "→":
                    cur = dict(root=root, sec=section, drv=prefix, senses=[""], ex=[], page=number + 1)
                    entries.append(cur); prefix = ""; mode = "head"; bracket = False
                continue
            if cur is None: continue
            if ch == "♦": mode = "num"; cur["senses"].append(""); continue
            if ch == "≻": mode = "ex"; cur["ex"].append(["", ""]); continue
            if ch == "≃": mode = "syn"; put("syn", ";"); continue
            if ch in "⊗": mode = "ant"; put("ant", ";"); continue
            if ch == "▶": mode = "see"; continue
            if ch == "≬": mode = "dial"; continue
            if ch in "⋎⋏": mode = "skip"; continue
            if colour in (POEM, NOTE): mode = "skip"; continue
            if colour == INDIGO: 
                if font.startswith("SFBI") and mode == "head": put("head", nl + ch)      # last letter of some words
                continue
            if colour == TAG: put("tags", nl + ch if ch != " " else " "); continue
            if mode == "head" and font.startswith("SFRM") and ch in "[]": bracket = ch == "["; continue
            if mode == "head" and bracket:
                if colour == BLUE and font == "SFBI1095": put("var", nl + ch)
                continue
            if mode == "head":
                if colour == BLUE and (font == "SFBI1095" or font == "CMMI10" or (font in ("CMMI6", "CMMI8") and ch == "w")):
                    put("head", nl + ("ʷ" if font in ("CMMI6", "CMMI8") else ch)); continue
                if colour == 0 and font == "SFBI1095": put("head", ch); continue
                if colour == 0 and font == "SFRM1095" and ch.strip(): mode = "gloss"
                else: continue
            if mode == "num":
                if colour == 0 and font.startswith("SFRM10") and ch.strip(): mode = "gloss"
                else: continue
            if mode == "gloss" and colour == 0 and font.startswith(("SFRM10", "SFSS", "SFBI", "SFTI")): cur["senses"][-1] += nl + ch
            elif mode == "ex":
                if colour in (BLUE, RED) and font.startswith(("SFTI", "CMMI10")): cur["ex"][-1][0] += nl + ch
                elif colour in (BLUE, RED) and font in ("CMMI6", "CMMI8") and ch in "yw": cur["ex"][-1][0] += nl + (" " if ch == "y" else "ʷ")
                elif colour == 0 and font.startswith("SFRM10"): cur["ex"][-1][1] += nl + ch
            elif mode == "syn" and colour == ORANGE and font.startswith(("SFBI", "CMMI10")): put("syn", nl + ch)
            elif mode == "ant" and font.startswith(("SFBI", "CMMI10")): put("ant", nl + ch)
            elif mode == "dial":
                if colour == DARKRED and font.startswith("SFRM") and ch == ":": put("dial", ";")
                if colour == REGION: region = (region if not region.endswith("]") else "") + ch; 
                elif colour == DARKRED and font.startswith(("SFBI", "CMMI9")): put("dial", nl + ch) if cur.get("_r") == region else (put("dial", f"|{region}|{ch}"), cur.update(_r=region))

    out = []
    for e in entries:
        head = amz(e.get("head", ""))
        forms = [f.strip(" .") for f in re.split(r"[,;]", head) if f.strip(" .")]
        senses = [s for s in (clean(x) for x in e["senses"]) if re.search(r"\w{2}", s)]
        tags = clean(e.get("tags", ""))
        if not forms: continue
        forms[0] = re.sub(r"[ !]+$", "", forms[0].split("/")[0])
        if not re.search(r"\w", forms[0]): continue
        verb = any(f.startswith(("ar ", "ur ")) for f in forms[1:])
        words = lambda t: [w for w in (amz(x).split(",")[0].strip() for x in re.split(r"[;|]", t)) if re.fullmatch(r"[^\W\d_]+([ '-][^\W\d_]+)*", w)]
        dial = {}
        for r, body in re.findall(r"\|\[?([^|\]]*)\]?\|([^|]*)", e.get("dial", "")):
            ws = [w for w in (amz(x) for x in re.split(r"[,;]", body)) if len(w) > 1]
            if ws: dial.setdefault(clean(r).strip("[] ").lower(), []).extend(ws)
        ex = []
        for a, f in e["ex"]:
            a = "".join({**SPELL, "Š": "C", "Ġ": "Ɣ"}.get(c, c) for c in re.sub("[«»]", "", clean(a))); f = clean(re.sub("[«»]", "", f).strip().lstrip(":"))
            if 2 < len(a) < 90 and 2 < len(f) < 140: ex.append([a, f])
        if not senses and re.search(r"(dim|augm)", tags) and out and out[-1]["sec"] == e["sec"]:
            senses = [("petit : " if "dim" in tags else "grand : ") + out[-1]["m"][0].split(" : ")[-1]] if out[-1]["m"] else []
        out.append(dict(w=forms[0], var=words(e.get("var", "")), forms=forms[1:], verb=verb, root=clean(e["root"]), sec=e["sec"], drv=e["drv"], tags=tags,
                        m=[re.sub("^Et(?=re|at)", "Êt" if x.startswith("Etre") else "Ét", x) for x in senses], syn=words(e.get("syn", "")), ant=words(e.get("ant", "")), dial=dial, ex=ex[:MAX_EXAMPLES], page=e["page"]))
    OUT_FILE.parent.mkdir(exist_ok=True)
    OUT_FILE.write_text("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in out) + "\n]\n", encoding="utf8")
    print(len(out), "words,", len({x["sec"] for x in out}), "root sections,", sum(x["verb"] for x in out), "verbs,",
          sum(bool(x["syn"]) for x in out), "with synonyms,", sum(not x["m"] for x in out), "without a meaning")

if __name__ == "__main__":
    main()
