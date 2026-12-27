"""Agaraw n wawal amazigh: build the static dictionary data in docs/data/ from open sources.

Run:  python scripts/build_dictionary.py
Needs: Python 3.10+, git. No other packages.
"""
import collections, csv, difflib, json, re, subprocess, unicodedata, urllib.parse, urllib.request
from pathlib import Path


# ============================== CONFIG ==============================
ROOT = Path(__file__).resolve().parent.parent
SOURCES_DIR = ROOT / "sources_cache"        # downloads (ignored by git)
OUT_DIR = ROOT / "docs" / "data"
CORRECTIONS = ROOT / "data" / "corrections.csv"     # origins fixed by hand, always win

# Switch a source on only when you have the right to republish it.
ENABLED = {
    "dglai":   True,   # IRCAM general dictionary, fr/ar/en (a copy is labelled CC BY-NC 4.0)
    "ahansal": True,   # Zaouiat Ahansal Tamazight-English (its authors invite adaptation)
    "verbs":   True,   # 3,000 conjugated verbs, fr/ar/en (CC BY 4.0)
    "wold":    True,   # Tarifit vocabulary by M. Kossmann, World Loanword Database (CC BY 4.0)
    "kaikki":  True,   # Wiktionary Tarifit, Tashelhit, Central Atlas (CC BY-SA); needs internet access to kaikki.org
    "wikt":    True,   # Wiktionary words via Open Multilingual Wordnet (CC BY-SA)
    "amaniss": True,   # Central Atlas-French, A. Amaniss, 2012 (permission reported by the maintainer), data/amaniss.json
    "gram":    True,   # IRCAM/INALCO grammatical vocabulary, 2009, fr/ar/en (permission reported by the maintainer), data/ircam_grammar.csv
    "media":   True,   # IRCAM media vocabulary, 2008, fr/en (permission reported by the maintainer), data/ircam_media.csv
    "geol":    True,   # IRCAM geology lexicon, S. Kamel, 2006, fr (permission reported by the maintainer), data/ircam_geology.csv
    "conj":    True,   # IRCAM conjugation manual, 2012, verbs with fr/ar glosses, data/ircam_verbs.csv
    "ngram":   True,   # words of IRCAM's Nouvelle grammaire, 2008, fr, data/ircam_new_grammar.csv
    "animal":  True,   # Lexique animal, M. Oussous, Tawalt, fr/ar, used if data/animals.csv is present
    "wirra":   True,   # Central Atlas-French, dialect of the Ayt Wirra, B. Oussikoum, IRCAM (permission reported by the maintainer), data/ayt_wirra.csv
    "tafsut":  True,   # Kabyle maths lexicon, fr (CC BY 4.0)
    "oulhaj":  True,   # English-Tashelhit, L. Oulhaj (permission reported by the maintainer)
    "dallet":  True,   # Kabyle-French, J.-M. Dallet, 1982 (permission reported by the maintainer)
}
BUILD_SENTENCES = True          # Kabyle-French example sentences (Tatoeba, CC BY 2.0 FR)
SENTENCES_PER_WORD = 4
EXAMPLES_PER_WORD = 5            # examples shown under a word of the Ayt Wirra dictionary
SENTENCE_WORDS = (2, 9)
MAX_SENTENCES = 30000
MAX_ENTRIES_PER_MEANING = 12
MAX_SYNONYMS = 12
MIN_SYNONYM_SCORE = 0.9          # 3.0 = identical glosses in French, Arabic and English
MAX_DIALECT_MATCHES = 8
MAX_ALTERNATIVES = 8            # words offered in place of a loan
MIN_LOAN_CONSONANTS = 3         # shared consonants needed to suspect an Arabic loan
MAX_FAMILY = 24                 # words shown for one root
MAX_POLYSEMY_SINGLE_PIVOT = 3   # one pivot is trusted only if its word has <= this many meanings

KAIKKI = {"rif": "Tarifit", "shi": "Tashelhit", "tzm": "Central Atlas Tamazight"}
KAIKKI_URL = "https://kaikki.org/dictionary/{0}/kaikki.org-dictionary-{1}.jsonl"

LANGS = {  # site code -> WordNet code
    "fr": "fra", "ar": "arb", "en": "eng", "zh": "cmn", "ja": "jpn", "ko": "kor", "es": "spa",
    "it": "ita", "de": "deu", "ru": "rus", "pt": "por", "nl": "nld", "ca": "cat", "pl": "pol",
    "sv": "swe", "no": "nob", "fa": "fas", "hi": "hin", "ms": "zsm", "id": "ind"}
REPOS = {
    "dglai": "madinal/amazigh-dictionary", "ahansal": "Lakhouane-Mehdi/awal-dictionary-source",
    "oulhaj": "madinal/english-amazigh-dictionary", "tiwizi": "kabylesystem/tiwizi",
    "tafsut": "az-dhb/kabyle-wordle", "omw": "omwn/omw-data",
    "verbs": "agnagay/Amazigh-conjugation-dataset", "wold": "lexibank/wold", "dallet_refs": "sferhah/DigitizedDallet"}
# ====================================================================

VARIETY = {"dglai": "zgh", "ahansal": "tzm", "oulhaj": "shi", "dallet": "kab", "tafsut": "kab", "verbs": "zgh", "wold": "rif", "amaniss": "tzm", "gram": "zgh", "media": "zgh", "geol": "zgh", "conj": "zgh", "ngram": "zgh", "animal": "mul", "wirra": "tzm"}
L2T = {"a":"ⴰ","b":"ⴱ","c":"ⵛ","č":"ⵞ","d":"ⴷ","ḍ":"ⴹ","e":"ⴻ","f":"ⴼ","g":"ⴳ","ǧ":"ⴵ","h":"ⵀ","ḥ":"ⵃ",
       "i":"ⵉ","j":"ⵊ","k":"ⴽ","l":"ⵍ","m":"ⵎ","n":"ⵏ","o":"ⵓ","p":"ⵒ","q":"ⵇ","ɣ":"ⵖ","r":"ⵔ","ṛ":"ⵕ",
       "s":"ⵙ","ṣ":"ⵚ","t":"ⵜ","ṭ":"ⵟ","u":"ⵓ","v":"ⵠ","w":"ⵡ","x":"ⵅ","y":"ⵢ","z":"ⵣ","ẓ":"ⵥ","ɛ":"ⵄ","ʷ":"ⵯ","ţ":"ⵜⵙ","ḷ":"ⵍ"}
T2L = {t: l for l, t in L2T.items() if l not in "oţḷ"}


def repo(key):
    path = SOURCES_DIR / key
    if not path.exists():
        SOURCES_DIR.mkdir(exist_ok=True)
        print("downloading", REPOS[key])
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"https://github.com/{REPOS[key]}", str(path)], check=True)
    return path

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def nfc(s):
    return unicodedata.normalize("NFC", s or "").strip()

def silent_e(t):
    """Standard spelling: the silent vowel is written only between two identical consonants (akrer), as in IRCAM's dictionary."""
    def keep(m):
        a, b = t[:m.start()].rstrip("ⵯ")[-1:], t[m.end():][:1]
        return "ⴻ" if a == b and a.strip() else ""
    return re.sub("ⴻ+", keep, t or "") or t

def to_tif(s):
    return silent_e("".join(L2T.get(c, c) for c in nfc(s).lower()))

def to_lat(s):
    return "".join(T2L.get(c, c) for c in nfc(s))

def norm_ar(s):
    s = re.sub("[\u064b-\u0652\u0670\u0640]", "", s)
    s = re.sub("[أإآٱ]", "ا", s)
    return re.sub(r"^ال(?=..)", "", s.strip())

def pieces(text, lang):
    """Split a gloss into comparable words or short phrases."""
    out = set()
    text = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text or "")
    for p in re.split(r"[,;/|،؛.]", text):
        p = re.sub(r"\s+", " ", p).strip().lower().replace("’", "'")
        if lang == "en": p = re.sub(r"^(to be|to|a|an|the) ", "", p)
        if lang == "fr": p = re.sub(r"^(le |la |les |un |une |des |l'|se |s')", "", p)
        if lang == "ar": p = norm_ar(p)
        if p and len(p) < 40: out.add(p)
    return out

# ------------------------------ sources ------------------------------
# entry = dict(t=tifinagh, l=latin, p=pos, v=variety, s=source, pl=plural, cs=construct, m=[[fr, ar, en], ...])

def src_dglai():
    r = repo("dglai"); names = load(r / "posmap.json")
    for (tif, lat, pos, cs, pl), senses in load(r / "dictionary.json"):
        name = names[pos] if isinstance(pos, int) and pos < len(names) else ""
        p = "v" if name == "verbe" else "r" if name.startswith("adverbe") else "a" if name == "adjectif" else "n" if name.startswith("nom") else ""
        m = [[nfc(f), nfc(a), nfc(re.split(r"\s*\.?\s*rel\.?\s*≈", e or "")[0])] for f, a, e in senses]
        yield dict(t=nfc(tif), l=nfc(lat).replace("ⵅ", "x"), p=p, pl=nfc(pl), cs=nfc(cs), m=m)

def src_ahansal():
    fix = [("sh", "c"), ("gh", "ɣ"), ("kh", "x"), ("H", "ḥ"), ("ď", "ḍ"), ("Ď", "ḍ"), ("ş", "ṣ"), ("ţ", "ṭ"), ("š", "c"), ("ġ", "ɣ"), ("3", "ɛ")]
    merged = collections.OrderedDict()
    for x in load(repo("ahansal") / "src/data/dictionary.json"):
        if x["section"] == "God Phrases": continue
        en = nfc(x["english"]).replace("*", "").replace(", ", " – "); p = "v" if en.startswith("to ") else ""
        for w in re.split(r"[;/,]", re.sub(r"\([^)]*\)", "", nfc(x["tamazight"]))):
            for a, b in fix: w = w.replace(a, b)
            w = re.sub(r"\s+", " ", w.replace("*", "").lower()).strip(" -")
            if w and len(w.split()) <= 4 and re.fullmatch(r"[a-zɣɛḥḍṭṣṛẓ' -]+", w):
                merged.setdefault((w, p), []).append(en)
    for (w, p), ens in merged.items():
        yield dict(t=to_tif(w), l=w, p=p, m=[["", "", e] for e in dict.fromkeys(ens)])

TENSES = ("ao", "acc", "accn", "inacc")
PERSONS = ("s1", "s2", "s3", "p1", "p2", "p3")

def verb_rows():
    return load(repo("verbs") / "data/amazigh-conjugation-dataset-v1.0.json")

def flat(x):
    """All strings inside a nested value."""
    if isinstance(x, str): return [x] if x.strip() else []
    if isinstance(x, dict): x = x.values()
    return [s for v in x or () for s in flat(v)]

def src_verbs():
    clean = lambda g: re.sub(r"\s+", " ", re.sub(r"^\s*\d+\s*[.)-]\s*", "", g or "")).strip()
    for x in verb_rows():
        fr, en = ([clean(g) for g in flat(x.get(k))] for k in ("fr", "en"))
        ar = [clean(g) for t in flat(x.get("ar")) for g in t.split("\n") if g.strip()]
        n = max(len(fr), len(ar), len(en), 1)
        # the three gloss lists only line up when they have the same length
        same = len(fr) == len(ar) == len(en)
        m = [[*t] for t in zip(fr, ar, en)] if same else [["; ".join(fr), "، ".join(ar), "; ".join(en)]]
        yield dict(t=nfc(x["lemma"]), l=to_lat(x["lemma"]), p="v", m=m)

def write_verbs():
    """Conjugation tables: lemma -> [[pattern, [12 forms] * 4 tenses, imperative, intensive imperative], ...]"""
    out = collections.defaultdict(list)
    for x in verb_rows():
        rows = [[nfc(x[t][p][g]) for p in PERSONS for g in "mf"] for t in TENSES]
        imp = [[nfc(x[k]["s"]["m"]), *(nfc(x[k]["p"][g]) for g in ("m1", "m2", "f"))] for k in ("imp", "impi")]
        out[nfc(x["lemma"])].append([re.sub(r"\D", "", x["ConjugationForm"]), *rows, *imp])
    return out

def src_wold():
    """Tarifit. Regular sound changes are written back in the common spelling: r-bar -> l, long a -> ar."""
    base = repo("wold") / "cldf"
    names = {r["ID"]: r["Name"] for r in csv.DictReader((base / "parameters.csv").open(encoding="utf8"))}
    swap = [("đ’", "ḍ"), ("t’", "ṭ"), ("z’", "ẓ"), ("s’", "ṣ"), ("r’", "ṛ"), ("ā’", "ar"), ("ā", "ar"), ("ŧ", "t"), ("đ", "d"),
            ("ƀ", "b"), ("ř", "l"), ("ə", "e"), ("š", "c"), ("ž", "j"), ("ħ", "ḥ"), ("ʕ", "ɛ"), ("ç", "k"), ("ŋ", "n"), ("ʔ", ""), ("’", ""), ("‘", "")]
    donors = collections.defaultdict(list)
    for b in csv.DictReader((base / "borrowings.csv").open(encoding="utf8")):
        donors[b["Target_Form_ID"]].append((b["Source_relation"] != "immediate", donor_code(b["Source_languoid"]), b["Source_word"]))
    merged, origin = collections.OrderedDict(), {}
    for x in csv.DictReader((base / "forms.csv").open(encoding="utf8")):
        if x["Language_ID"] != "TarifiytBerber": continue
        en = re.sub(r"\(\d+\)$", "", names[x["Parameter_ID"]]).strip()
        p = "v" if en.startswith("to ") else "n" if en.startswith("the ") else ""
        w = unicodedata.normalize("NFC", x["Value"]).strip()
        for a, b in swap: w = w.replace(a, b)
        w = re.sub(r"\([^)]*\)|[=?.-]", "", w).strip()
        if w and len(w.split()) <= 4 and re.fullmatch(r"[a-zɣɛḥḍṭṣṛẓčǧ ]+", w):
            merged.setdefault((w, p), []).append(re.sub("^the ", "", en))
            grade = x["Borrowed"][:1]
            if grade in "123":                            # clearly, probably, perhaps borrowed
                _, code, word = min(donors.get(x["ID"]) or [(0, "", "")], key=lambda d: d[0])
                if code != "ber": origin[w, p] = [code, word, 1 if grade == "3" else 2]
            elif grade in "45": origin.setdefault((w, p), ["ber", "", 2])
    for (w, p), ens in merged.items():
        yield dict(t=to_tif(w), l=w, p=p, m=[["", "", e] for e in dict.fromkeys(ens)], o=origin.get((w, p)))

DONORS = [("arab", "ar"), ("spanish", "es"), ("french", "fr"), ("latin", "la"), ("turk", "tr"), ("berber", "ber")]

def donor_code(name):
    return next((c for k, c in DONORS if k in name.lower()), "")

FORM_OF = re.compile(r"\b(state|plural|singular|participle|imperative|aorist|perfective|imperfective|spelling|alternative form) of \S+( \(.*\))?\.?$")

def src_kaikki():
    """Wiktionary lemmas. Inflected forms ("plural of ...") are skipped."""
    folder = SOURCES_DIR / "kaikki"; folder.mkdir(parents=True, exist_ok=True)
    tif = re.compile("^[\u2d30-\u2d7f -]+$"); lat = re.compile(r"^[a-zɣɛḥḍṭṣṛẓčǧʷřţ -]+$")
    for code, name in KAIKKI.items():
        path = folder / f"{code}.jsonl"
        if not path.exists():
            url = KAIKKI_URL.format(urllib.parse.quote(name), name.replace(" ", ""))
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "amawal-dictionary-build"})
                with urllib.request.urlopen(req, timeout=300) as r: path.write_bytes(r.read())
            except OSError as err:
                print(f"  kaikki {name}: not available ({err}), skipped"); continue
        for line in path.open(encoding="utf8"):
            if not line.strip(): continue
            x = json.loads(line)
            p = {"verb": "v", "noun": "n", "adj": "a", "adv": "r"}.get(x.get("pos"), "")
            if x.get("pos") in ("character", "prefix", "suffix", "circumfix", "name", "symbol"): continue
            en = [g["glosses"][-1] for g in x.get("senses", []) if g.get("glosses") and not g.get("form_of") and not g.get("alt_of")
                  and "form-of" not in g.get("tags", []) and not FORM_OF.search(g["glosses"][-1])]
            if not en: continue
            names = [nfc(x["word"]).lower()] + [nfc(f.get("form")).lower() for f in x.get("forms", [])
                     if {"romanization", "alternative", "Tifinagh", "canonical"} & set(f.get("tags", []))]
            t = next((w for w in names if tif.match(w)), ""); l = next((w for w in names if lat.match(w)), "")
            if not t and not l or re.search("^-|-$", t or l): continue      # affixes
            if "ř" in t + l: l = (l or to_lat(t)).replace("ř", "l"); t = to_tif(l)   # same spelling as src_wold
            pl = next((nfc(f["form"]) for f in x.get("forms", []) if f.get("tags") == ["plural"]), "")
            o = None
            for tpl in x.get("etymology_templates", []):
                a = tpl.get("args", {}); src = a.get("2", "")
                if re.fullmatch(r"l?bor\+?|slbor|ubor|der\+?|uder\+?|inh\+?", tpl.get("name", "")):
                    lang = "ar" if re.match(r"ar(-|$)|ary$|arq$|xaa$|aao$", src) else {"es": "es", "fr": "fr", "la": "la", "ota": "tr", "ber-pro": "ber", "ber": "ber"}.get(src, "")
                    if lang: o = [lang, a.get("3", "") if lang != "ber" else "", 2]; break
            yield dict(o=o, t=t or to_tif(l), l=l or to_lat(t), p=p, v=code, pl=to_tif(pl.replace("ř", "l")) if pl != "-" else "",
                       m=[["", "", ("to " if p == "v" and not g.startswith("to ") else "") + g] for g in en])

def src_tafsut():
    for x in load(repo("tafsut") / "src/data/kabyle/candidates.json"):
        fr = [g["text"] for g in x["glosses"] or [] if g["lang"] == "fra"]
        if fr and "tafsut" in x["source"]:
            yield dict(t=to_tif(x["word"]), l=nfc(x["word"]), p="", m=[[f, "", ""] for f in fr])

def src_amaniss():
    """Built from the book's PDF by import_amaniss.py. Carries the author's own roots, synonyms and dialect notes."""
    for x in load(ROOT / "data" / "amaniss.json"):
        w = x["w"]
        if not x["m"] or not re.fullmatch(r"[^\W\d_]+([ '-][^\W\d_]+)*", w): continue
        p = "v" if x["verb"] else "n" if re.search(r"n\.\s?[mf]|dim\.|augm\.|plur|sing", x["tags"]) or x["forms"] or re.match("t?[aiu]", w) else ""
        pl = x["forms"][0] if p == "n" and x["forms"] and re.fullmatch(r"[^\W\d_]+([ -][^\W\d_]+)*", x["forms"][0]) else ""
        root = x["root"].lower().translate(str.maketrans({"š": "c", "ġ": "ɣ", "ε": "ɛ", " ": "", ".": "", "e": "ɛ" if "ɛ" in w else "e"}))
        yield dict(t=to_tif(w), l=w, p=p, pl=to_tif(pl), m=[[g, "", ""] for g in x["m"]], root=root, sec=x["sec"], drv=x["drv"],
                   syn=x["syn"], ant=x["ant"], dial=x["dial"], ex=x["ex"], forms=", ".join(x["forms"][:3]) if p == "v" else "")

def src_csv(name):
    """IRCAM subject vocabularies, one CSV line per word. borrowed_from is "fr:zinc" when the book records the borrowing, "fr?:film" when it was judged from the form."""
    with (ROOT / "data" / f"{name}.csv").open(encoding="utf8", newline="") as f:
        for r in csv.DictReader(f):
            lang, _, word = r["borrowed_from"].partition(":")
            yield dict(t=r["tifinagh"], l=r["word"], p=r["type"], pl=to_tif(r["plural"]), cs=to_tif(r["construct"]), forms=r["verb_forms"],
                       m=[[r["french"], r["arabic"], r["english"]]], o=[lang.rstrip("?"), word, 1 if lang.endswith("?") else 2] if lang else None)

def src_gram(): return src_csv("ircam_grammar")
def src_media(): return src_csv("ircam_media")
def src_geol(): return src_csv("ircam_geology")
def src_ngram(): return src_csv("ircam_new_grammar")

def src_animal():
    """Names collected from many dialects, so they carry no single dialect label."""
    if not (ROOT / "data" / "animals.csv").exists(): return []
    words = collections.OrderedDict()
    for e in src_csv("animals"):
        w = words.setdefault((e["l"], e["p"]), e)
        if w is not e:
            w["m"] += e["m"]; w["o"] = w["o"] or e["o"]; w["pl"] = w["pl"] or e["pl"]
    return words.values()

def src_wirra():
    """One line per meaning; the meanings of a word are grouped. English and Arabic are machine translations that
    WordNet links to the French word: they are shown as such (4th item = 1) and never count as evidence."""
    words = collections.OrderedDict()
    with (ROOT / "data" / "ayt_wirra.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            e = words.setdefault((r["word"], r["type"]), dict(t=to_tif(r["word"]), l=r["word"], p=r["type"], pl="", cs="", forms="", m=[], ex=[]))
            e["pl"] = e["pl"] or to_tif(r["plural"]); e["cs"] = e["cs"] or to_tif(r["construct"]); e["forms"] = e["forms"] or r["verb_forms"]
            if r["borrowed_from"]: lang, _, w = r["borrowed_from"].partition(":"); e["o"] = [lang, w, 2]
            low = lambda x: x if re.match(r"(?:Dieu|Ange|Gabriel|Satan|Coran|Ramadan|Islam|Maroc|[A-ZÀ-Ý]{2})", x) else x[:1].lower() + x[1:]
            fr, full = low(r["french"]), low(r["definition"])
            if full != fr and full.endswith(": " + fr): full = full[:-len(fr) - 2]
            if full != fr: fr += " (" + full.replace("(", "[").replace(")", "]") + ")"
            m = [fr, r["arabic"], r["english"]] + ([1] if r["arabic"] or r["english"] else [])
            if m not in e["m"]: e["m"].append(m)
            x = [r["example"], r["example_french"]]
            if x[0] and x not in e["ex"] and len(e["ex"]) < EXAMPLES_PER_WORD: e["ex"].append(x)
    return words.values()

def manual_verbs():
    """Verb -> its conjugation patterns and [French, Arabic] senses, from the conjugation manual"""
    out = collections.OrderedDict()
    with (ROOT / "data" / "ircam_verbs.csv").open(encoding="utf8", newline="") as f:
        for r in csv.DictReader(f):
            v = out.setdefault(r["tifinagh"], dict(l=r["word"], types=[], m=[]))
            v["types"] += [int(n) for n in r["pattern"].split("/") if n and int(n) not in v["types"]]
            v["m"].append([r["french"], r["arabic"], ""])
    return out

def src_conj():
    for t, v in manual_verbs().items(): yield dict(t=t, l=v["l"], p="v", m=v["m"])

def src_oulhaj():
    merged = collections.OrderedDict()
    for e in load(repo("oulhaj") / "data/dictionary_data_v2.json"):
        for t in e["ts"]:
            p = {"(n.)": "n", "(v.)": "v", "(adj.)": "a", "(adv.)": "r"}.get(t["tn"], "")
            for d in t["ds"]:
                for s in d["sts"]:
                    for tr in s["tr"]:
                        w = nfc(re.sub(r"\([^)]*\)", "", tr["aw"])).lower().split(",")[0].strip()
                        if w and re.fullmatch(r"[a-zɣɛḥḍṭṣṛẓʷ' -]+", w) and len(w.split()) <= 4:
                            merged.setdefault((w, p), []).append(("to " if p == "v" else "") + nfc(e["e"]))
    for (w, p), ens in merged.items():
        yield dict(t=to_tif(w), l=w, p=p, m=[["", "", e] for e in dict.fromkeys(ens)])

def src_dallet():
    """Kabyle. Phonetic marks (labialised, affricate, spirant letters) are written back in the usual spelling."""
    marks = str.maketrans({"ʷ": "", "ᵂ": "", "ţ": "t", "ġ": "g", "ḋ": "d", "ḱ": "k", "ḃ": "b", "ṫ": "t", "ž": "z", "ż": "ẓ", "ċ": "c"})
    refs = {}
    def walk(node):                                       # Dallet's own etymological notes
        if isinstance(node, dict):
            if "meanings" in node:
                note = " | ".join(node.get("etymologicalReferences") or [])
                # "ar.", and B. = Beaussier, K. = Kazimirski, both dictionaries of Arabic
                lang = "ar" if re.search(r"\bar\b|(^|\W)[BK]\.?(\W|$)", note) else "fr" if re.match("fr\\b", note) else "la" if re.match("lat\\b", note) else "tr" if "turc" in note else ""
                for name in [node.get("name")] + (node.get("dalletNames") or []):
                    if name and lang: refs.setdefault(nfc(name), [lang, "", 1 if "?" in note else 2])
            for v in node.values(): walk(v)
        elif isinstance(node, list):
            for v in node: walk(v)
    walk(load(repo("dallet_refs") / "DigitizedDallet/wwwroot/dictionary.json"))
    for x in load(repo("tiwizi") / "data/dict.json"):
        w = nfc(x["w"]).lower().translate(marks)
        if not re.fullmatch(r"[a-zɣɛḥḍṭṣṛẓčǧ]+(['’ -][a-zɣɛḥḍṭṣṛẓčǧ]+)*", w): continue
        m = []
        for sense in x["m"]:
            # "Mm. ss. que ..." only points to a neighbouring entry
            g = " ; ".join(f.strip().rstrip(".") for f in sense["fr"] if f and "#NULL" not in f and not re.match(r"M?m\. ?ss|Id\.|V\. ", f, re.I))
            if g: m.append([g, "", ""])
        if not m: continue
        head = m[0][0]
        first = re.split(r"[ ,;.’']", re.sub(r"^(Se |S['’])", "", head))[0].lower()
        infinitive = bool(re.search(r"(er|ir|re|oir)$", first)) or head.startswith(("Se ", "S'", "S’"))
        nominal = bool(re.match(r"[aiutl]", w))
        p = "v" if infinitive and not nominal else "n" if nominal and not infinitive else ""
        yield dict(t=to_tif(w), l=w, p=p, m=m, o=refs.get(nfc(x["w"])))

# ------------------------------ relations ------------------------------

STOP = set("être etre avoir faire fait faite action acte chose quelque quelqu personne celui celle ceux dans avec sans pour plus moins très tres petit petite grand grande sorte espèce espece type plante arbre homme femme manière maniere rendre mettre devenir sont dont comme from with that this what which someone something person thing make made being become have very small large kind type plant tree action into over used state woman place".split())

def stems(m):
    """Rough word stems of a sense, to test if two words are related in meaning."""
    out = set()
    for text in (m[0], m[2]):
        for w in re.findall(r"[^\W\d_]{4,}", unicodedata.normalize("NFD", re.sub(r"\([^)]*\)", " ", text.lower())).encode("ascii", "ignore").decode()):
            if w not in STOP: out.add(w[:5])
    for w in re.findall("[\u0621-\u064a]{3,}", norm_ar(m[1])):
        out.add(re.sub("[اويةىءئؤ]", "", re.sub("^(ال|مت|م|ت)", "", w)) or w)
    return {x for x in out if len(x) >= 3}

def skeletons(e):
    """Possible consonant roots of a word: [(root, derivation prefix), ...]"""
    w = e["l"].replace("ʷ", "").lower()
    if not re.fullmatch(r"[^\W\d_]+", w): return []
    verb = e["p"] == "v"
    if not verb:
        if re.fullmatch(r"t[aiu]?.{2,}t", w): w = w[1:-1]
        elif re.match(r"t[aiu]", w): w = w[1:]
        if re.match(r"[aiu]", w): w = w[1:]
    def key(x):
        x = re.sub(r"[aeiou]", "", x)
        return re.sub(r"(.)\1+", r"\1", x)
    out = [(key(w), "")]
    rules = [(r"^(ss|zz|s|z)(?=.)", "s"), (r"^(ttya|ttw|ttu|tt)(?=.)", "tt"), (r"^(mm|nm|my|m)(?=.)", "m")] if verb else \
            [(r"^(ss|s)(?=.)", "s"), (r"^(ms|m|n)(?=.)", "ag")]
    for pat, tag in rules:
        k = key(re.sub(pat, "", w, count=1))
        if k != out[0][0]: out.append((k, tag))
    return [(k, t) for k, t in out if 2 <= len(k) <= 5]

AR2C = {"ب":"b","ت":"t","ث":"t","ج":"j","ح":"ḥ","خ":"x","د":"d","ذ":"d","ر":"r","ز":"z","س":"s","ش":"c","ص":"s","ض":"T","ط":"T",
        "ظ":"T","ع":"ɛ","غ":"ɣ","ف":"f","ق":"q","ك":"k","ل":"l","م":"m","ن":"n","ه":"h"}
TZ2C = {"ḍ":"T","ṭ":"T","ṣ":"s","ẓ":"z","ṛ":"r","ḷ":"l","č":"c","ǧ":"j","v":"b"}

def squeeze(s):
    return re.sub(r"(.)\1+", r"\1", s)

def arabic_shape(word):
    return squeeze("".join(AR2C.get(c, "") for c in norm_ar(word)))

def amazigh_shapes(word):
    """Consonants of a word, with and without the feminine t...t and the Arabic article l-."""
    forms = {word}
    if re.fullmatch(r"t.+t", word): forms |= {word[1:-1], word[1:]}
    if re.fullmatch(r"(l|(.)\2).+t", word): forms.add(word[:-1])
    forms |= {f[1:] for f in list(forms) if f.startswith("l")}
    return {squeeze("".join(TZ2C.get(c, c) for c in f if c not in "aeiouwyʷ")) for f in forms}

def international(e, shapes):
    """True for words such as cholera or Eritrea, which look alike in Arabic and in European languages."""
    for m in e["m"]:
        for w in pieces(m[0], "fr") | pieces(m[2], "en"):
            w = unicodedata.normalize("NFD", w).encode("ascii", "ignore").decode()
            for a, b in (("ch", "k"), ("ph", "f"), ("th", "t"), ("qu", "k"), ("x", "ks"), ("c", "k"), ("p", "b"), ("v", "f"), ("g", "j")): w = w.replace(a, b)
            w = squeeze(re.sub("[aeiouyhw]", "", re.sub("[^a-z]", "", w)))
            if len(w) >= 2 and any(difflib.SequenceMatcher(None, w, s.replace("T", "t").replace("ɣ", "j").replace("q", "k").replace("c", "k")).ratio() >= 0.66 for s in shapes): return True
    return False

def same_meaning(a, b):
    """The main gloss of one word is a gloss of the other, in French or English."""
    for x, l in ((0, "fr"), (2, "en")):
        ga, gb = ([pieces(m[x], l) for m in e["m"]] for e in (a, b))
        if ga and gb and (ga[0] & set().union(*gb) or gb[0] & set().union(*ga)): return True
    return False

def find_loans(entries, arabic):
    """Mark likely Arabic loans: the word has the same consonants as an Arabic word of the same meaning."""
    fixed = {}
    if CORRECTIONS.exists():
        for r in csv.DictReader(CORRECTIONS.open(encoding="utf8")):
            code = {"amazigh": "ber", "loan": ""}.get(r["origin"].strip(), r["origin"].strip())
            fixed[nfc(r["word"]).lower(), r["dialect"].strip()] = [code, r["source_word"].strip(), 2]
    for e in entries:
        fix = fixed.get((e["l"].lower(), e["v"])) or fixed.get((e["l"].lower(), "all"))
        if fix: e["o"] = fix
    known = collections.defaultdict(list)
    # looser key, so that tyyara, tiara and ttiyara meet: no vowels, no y/w, no emphasis
    loose = lambda w: squeeze("".join(TZ2C.get(c, c) for c in w if c not in "aeiouwyʷ' -")).replace("T", "t")
    near = collections.defaultdict(list)
    fold = lambda w: re.sub("[eʷ' -]", "", w)
    st = [set().union(*map(stems, e["m"])) for e in entries]
    for i, e in enumerate(entries):
        if e.get("o"): known[fold(e["l"])].append(i); near[loose(e["l"])].append(i)
    for i, e in enumerate(entries):
        if e.get("o") or " " in e["l"]: continue
        shapes = amazigh_shapes(e["l"])
        words = set(arabic.get(i, ())) | {w for m in e["m"] for w in pieces(m[1], "ar")}
        article = e["p"] != "v" and re.match(r"l|(.)\1", e["l"])      # l- or its assimilated form (dd-, ss-...)
        need = MIN_LOAN_CONSONANTS - bool(article)
        hit = next((w for w in sorted(words) if " " not in w and len(arabic_shape(w)) >= need and arabic_shape(w) in shapes), None)
        if hit and not international(e, shapes): e["o"] = ["ar", hit, 1]; continue
        # The animal lexicon gives Amazigh names and marks its own loans, so the weaker clues below are not used on it
        if e["s"] == "animal" and not re.match(r"l[^aeiuo]", e["l"]): continue
        # Amazigh nouns start with a vowel or t; a noun starting with l- carries the Arabic article
        # or its assimilated form (ssuq, ttaksi). The Ahansal source leaves nouns unlabelled but writes verbs as "to ..."
        noun = e["p"] == "n" or (e["s"] == "ahansal" and e["p"] == "")
        name = any(m[0][:1].isupper() and e["s"] not in ("amaniss", "dallet", "wirra") for m in e["m"])
        passive = any(re.match("Passif|Ss. pass", m[0]) for m in e["m"])
        if noun and not name and not passive and (re.match(r"l[^aeiuo]", e["l"]) or re.match(r"([cdḍjnrṛsṣtṭzẓ])\1.{3}", e["l"])): e["o"] = ["", "", 1]; continue
        for k in known.get(fold(e["l"]), ()):             # the same word is documented elsewhere
            if st[k] & st[i] and entries[k]["o"][0] != "ber": e["o"] = [*entries[k]["o"][:2], 1]; break
        if e.get("o") or len(loose(e["l"])) < 2 or " " in e["l"]: continue
        same = [k for k in near.get(loose(e["l"]), ()) if " " not in entries[k]["l"] and same_meaning(entries[k], e)]
        if same and all(is_loan(entries[k]) for k in same): e["o"] = [*entries[same[0]]["o"][:2], 1]

def is_loan(e):
    return bool(e.get("o")) and e["o"][0] != "ber"

def relations(entries):
    n = len(entries); rel = [dict() for _ in range(n)]
    # Synonyms: one sense of each word shares a gloss in at least two pivot languages.
    glo = [[[pieces(g, l) for g, l in zip(m if len(m) < 4 else [m[0], "", ""], ("fr", "ar", "en"))] for m in e["m"]] for e in entries]
    by = collections.defaultdict(set)
    for i, senses in enumerate(glo):
        for j, s in enumerate(senses):
            for k in range(3):
                for g in s[k]: by[k, g].add((i, j))
    syn = collections.defaultdict(lambda: collections.defaultdict(float))
    for i, senses in enumerate(glo):
        for j, s in enumerate(senses):
            score = collections.defaultdict(float); langs = collections.defaultdict(set)
            for k in range(3):
                for g in s[k]:
                    if len(by[k, g]) > 60: continue
                    for o in by[k, g]:
                        if o[0] != i: score[o] += 1 / max(len(s[k]), len(glo[o[0]][o[1]][k])); langs[o].add(k)
            for o, ls in langs.items():
                a, b = entries[i], entries[o[0]]
                if len(ls) >= 2 and a["t"] != b["t"] and a["p"] == b["p"] and a["p"] and score[o] >= MIN_SYNONYM_SCORE:
                    syn[i][o[0], j] = max(syn[i][o[0], j], score[o])
    # Same meaning in another variety: the main French or English gloss must match exactly.
    for i, senses in enumerate(glo):
        e = entries[i]; dia = collections.Counter()
        for j, s in enumerate(senses):
            for k in (0, 2):
                for g in pieces(re.split(r"[,;.]", e["m"][j][k])[0], ("fr", "ar", "en")[k]):
                    if len(by[k, g]) > 90: continue
                    for (o, oj) in by[k, g]:
                        b = entries[o]
                        if b["v"] and e["v"] and b["v"] != e["v"] and len(glo[o][oj][k]) <= 3 and (b["p"] == e["p"] or not b["p"] or not e["p"]) \
                           and (k == 0 or (e["p"] == "v") == e["m"][j][2].startswith("to ") | (e["p"] == "v" and e["v"] == "zgh")):
                            dia[o] += 1 / (1 + j + oj)
        if is_loan(e):                                    # words with this meaning that are not marked as loans
            alt = collections.Counter(dia)
            for (o, j), sc in syn[i].items(): alt[o] += sc
            for j, s in enumerate(senses):
                for k in (0, 2):
                    for g in pieces(re.split(r"[,;.]", e["m"][j][k])[0], ("fr", "ar", "en")[k]):
                        for (o, oj) in by[k, g] if len(by[k, g]) <= 90 else ():
                            b = entries[o]
                            if b["v"] == e["v"] and o != i and len(glo[o][oj][k]) <= 3 and (b["p"] == e["p"] or not b["p"] or not e["p"]): alt[o] += 1.5 / (1 + j + oj)
            seen, best = {e["t"]}, []
            for o, sc in sorted(alt.items(), key=lambda x: (-(entries[x[0]]["v"] == e["v"]), -bool(entries[x[0]].get("o")), -x[1])):
                if is_loan(entries[o]) or entries[o]["t"] in seen or " " in entries[o]["l"]: continue
                seen.add(entries[o]["t"]); best.append(o)
            if best: rel[i]["n"] = best[:MAX_ALTERNATIVES]
        seen, best = set(), []
        for o, _ in sorted(dia.items(), key=lambda x: (is_loan(entries[x[0]]), -x[1])):
            if (entries[o]["t"], entries[o]["v"]) in seen or any(o == q for q, _ in syn[i]): continue
            seen.add((entries[o]["t"], entries[o]["v"])); best.append(o)
        if best: rel[i]["d"] = best[:MAX_DIALECT_MATCHES]
        seen, best = set(), []
        for (o, j), _ in sorted(syn[i].items(), key=lambda x: -x[1]):
            if entries[o]["t"] not in seen: seen.add(entries[o]["t"]); best.append((j, o))
        if best:                                          # grouped by the sense they belong to
            per = collections.defaultdict(list)
            for j, o in best[:MAX_SYNONYMS]: per[j].append(o)
            rel[i]["s"] = sorted(per.items())
    # Root families: same consonants AND a shared meaning stem.
    st = [set().union(*map(stems, e["m"])) for e in entries]
    groups = collections.defaultdict(list)
    for i, e in enumerate(entries):
        for k, tag in skeletons(e): groups[k].append((i, tag))
    fam = collections.defaultdict(dict)
    for k, mem in groups.items():
        if len(mem) < 2: continue
        plain = [x for x in mem if not x[1]]
        if not plain: continue
        # start from the words that carry the bare root, then let related ones join through shared meaning
        left, clusters = list(mem), []
        while left:
            c = [left.pop(0)]; grew = True
            while grew:
                grew = False
                for x in left[:]:
                    if any(len(st[x[0]] & st[y[0]]) >= (1 if len(k) >= 3 else 3) for y in c[:6]):
                        c.append(x); left.remove(x); grew = True
            clusters.append(c)
        for c in clusters:
            if len({entries[i]["t"] for i, _ in c}) < 2 or not any(not t for _, t in c): continue
            for i, _ in c:
                old = fam.get(i)
                if not old or len(c) > len(old["c"]): fam[i] = dict(k=k, c=c)
    families, ids = [], {}
    for i, f in fam.items():
        key = (f["k"], f["c"][0][0])
        if key not in ids:
            seen, members = set(), []
            for o, t in sorted(f["c"], key=lambda x: (entries[x[0]]["p"] != "v", bool(x[1]), len(entries[x[0]]["t"]))):
                if entries[o]["t"] in seen: continue
                seen.add(entries[o]["t"]); members.append([o, t if entries[o]["p"] == "v" else ""])
            ids[key] = len(families); families.append([f["k"], members[:MAX_FAMILY]])
        rel[i]["r"] = ids[key]
    author_relations(entries, rel, families, st)
    stats = {k: sum(k in x for x in rel) for k in "sdran"}
    return [[x.get("s", 0), x.get("d", 0), x.get("r", -1), x.get("a", 0), x.get("n", 0)] for x in rel], families, stats

def author_relations(entries, rel, families, st):
    """Relations stated by an author come before the computed ones."""
    fold = lambda w: re.sub("[eʷ' -]", "", w)
    index = collections.defaultdict(list)
    for i, e in enumerate(entries): index[fold(e["l"])].append(i)
    def find(w, i, varieties):
        c = [o for o in index.get(fold(w), ()) if o != i and entries[o]["v"] in varieties]
        return sorted(c, key=lambda o: (entries[o]["s"] != entries[i]["s"], entries[o]["p"] != entries[i]["p"]))[:1]
    regions = {"kabylie": ("kab",), "sous": ("shi",), "rif": ("rif",)}
    sections = collections.defaultdict(list)
    for i, e in enumerate(entries):
        if "sec" not in e: continue
        sections[e["sec"]].append(i)
        for key, words in (("s", e["syn"]), ("a", e["ant"])):
            ids = list(dict.fromkeys(o for w in words for o in find(w, i, ("tzm", "zgh"))))
            if ids and key == "s": rel[i]["s"] = [(-1, ids)] + rel[i].get("s", [])
            elif ids: rel[i]["a"] = ids
        ids = list(dict.fromkeys(o for r, words in e["dial"].items() for w in words for o in find(w, i, regions.get(r, ()))))
        if ids: rel[i]["d"] = (ids + [o for o in rel[i].get("d", []) if o not in ids])[:MAX_DIALECT_MATCHES]
    for sec, own in sections.items():
        members = list(own)
        for i in own:                                     # the same word in the other sources, with its computed family
            for o in index[fold(entries[i]["l"])]:
                if "sec" in entries[o] or not st[o] & st[i]: continue
                members.append(o)
                if "r" in rel[o]: members += [x for x, _ in families[rel[o]["r"]][1] if "sec" not in entries[x]]
        seen, shown = set(), []
        order = {i: n for n, i in enumerate(dict.fromkeys(members))}
        for o in sorted(order, key=lambda o: (entries[o]["p"] != "v", order[o])):
            if fold(entries[o]["l"]) in seen: continue
            seen.add(fold(entries[o]["l"]))
            tag = {"s": "s", "ss": "s", "tu": "tt", "ttu": "tt", "tt": "tt", "m": "m", "mm": "m", "my": "m"}.get(entries[o].get("drv", ""), "") if entries[o]["p"] == "v" else ""
            shown.append([o, tag])
        if len(shown) < 2: continue
        families.append([entries[own[0]]["root"], shown[:MAX_FAMILY]])
        for o in order: rel[o]["r"] = len(families) - 1

# ------------------------------ wordnet ------------------------------

def load_wordnet():
    wns = repo("omw") / "wns"; codes = set(LANGS.values()) | {"kab", "shi", "tzm", "rif"}
    lex = {c: collections.defaultdict(list) for c in codes}
    files = sorted(wns.glob("*/wn-data-*.tab")) + sorted(wns.glob("wikt/wn-wikt-*.tab"))
    for f in files:
        code = f.stem.split("-")[-1]
        if code not in codes: continue
        for line in f.open(encoding="utf8"):
            c = line.rstrip("\n").split("\t")
            if len(c) >= 3 and c[1].split(":")[-1] == "lemma":
                w = nfc(c[2].replace("_", " ").replace("+", ""))
                if code in ("arb", "fas") and not re.search("[\u0600-\u06ff]", w): continue
                if w and w not in lex[code][c[0]]: lex[code][c[0]].append(w)
    return lex

def main():
    entries, seen, same, near = [], {}, collections.defaultdict(list), collections.defaultdict(list); spelled = set()
    def add(e, src):
        v = e.get("v") or VARIETY.get(src, "")
        for x in ("t", "pl", "cs"):
            if e.get(x): e[x] = silent_e(e[x])
        if "sec" not in e:                                # the same word of the same dialect from another source
            for k in [k for x in ((v,) if v != "mul" else ("mul", "zgh", "tzm", "shi")) for k in near[e["t"], x]]:
                b = entries[k]
                if b["s"] == src or (b["p"] and e["p"] and b["p"] != e["p"]): continue
                have = [set().union(*(pieces(m[x], l) for m in b["m"])) for x, l in enumerate(("fr", "ar", "en"))]
                new = [[pieces(m[x], l) for x, l in enumerate(("fr", "ar", "en"))] for m in e["m"]]
                if not any(n[x] & have[x] for n in new for x in range(3)): continue
                if src in ("conj", "animal"):             # only what is really new, or Arabic where there was none
                    b["m"] += [m for m, n in zip(e["m"], new) if not any(n[x] & have[x] for x in range(3)) or (n[1] and not have[1])]
                else: b["m"] += [m for m, n in zip(e["m"], new) if any(n[x] - have[x] for x in range(3))]
                b["p"] = b["p"] or e["p"]; b["pl"] = b.get("pl") or e.get("pl", ""); b["cs"] = b.get("cs") or e.get("cs", ""); b["forms"] = b.get("forms") or e.get("forms", "")
                if e.get("ex"): b["ex"] = (b.get("ex") or []) + [x for x in e["ex"] if x not in (b.get("ex") or [])]
                if e.get("o") and (not b.get("o") or b["o"][2] < e["o"][2]): b["o"] = e["o"]
                return k
        key = (e["t"], e["p"], src, e["l"]); spelled.add(key[:3])     # ger and gre are both ⴳⵔ: two words
        for k in same[key]:                               # merge true duplicates, keep homographs apart
            have = entries[k]["m"]
            if any(m in have for m in e["m"]):
                have += [m for m in e["m"] if m not in have]
                return k
        same[key].append(len(entries))
        e["s"] = src; e.setdefault("v", VARIETY.get(src, ""))
        seen[key] = len(entries); near[e["t"], e["v"]].append(len(entries)); entries.append(e)
        return seen[key]

    for name in ("dglai", "verbs", "conj", "gram", "ngram", "media", "geol", "ahansal", "wold", "amaniss", "wirra", "kaikki", "tafsut", "oulhaj", "animal", "dallet"):
        if ENABLED[name]:
            n = len(entries)
            for e in globals()["src_" + name]():
                if name == "verbs" and (e["t"], "v", "dglai") in spelled: continue    # already there with fuller glosses
                if e["t"] and any(any(m) for m in e["m"]): add(e, name)
            print(f"{name:8} {len(entries) - n:6} entries")

    lex = load_wordnet()
    # word -> meanings, for each pivot
    idx = {}
    for lang in ("fr", "ar", "en"):
        idx[lang] = collections.defaultdict(list)
        for syn, words in lex[LANGS[lang]].items():
            for w in words:
                for k in pieces(w, lang): idx[lang][k].append(syn)

    rank = {}      # (syn, entry) -> smaller is better: focused gloss, early sense
    support = collections.defaultdict(lambda: collections.defaultdict(set))   # syn -> entry -> pivots
    weak = set()
    for i, e in enumerate(entries):
        for order, m in enumerate(e["m"]):
            if len(m) > 3: m = [m[0], "", ""]                 # machine translations are not evidence
            hits = collections.defaultdict(set)
            for lang, gloss in zip(("fr", "ar", "en"), m):
                for w in pieces(gloss, lang):
                    syns = [s for s in idx[lang].get(w, ()) if not e["p"] or s[-1] == e["p"]]
                    for s in syns:
                        hits[s].add(lang)
                        if len(set(syns)) <= MAX_POLYSEMY_SINGLE_PIVOT: weak.add((s, i))
            size = sum(len(pieces(g, l)) for l, g in zip(("fr", "ar", "en"), m)) / max(1, sum(map(bool, m)))
            for s, piv in hits.items():
                if len(piv) > len(support[s][i]):
                    support[s][i] = piv; rank[s, i] = size + order + ("péj" in m[0]) * 3
    if ENABLED["wikt"]:
        n = len(entries)
        for code in ("kab", "shi", "tzm", "rif"):
            for syn, words in lex[code].items():
                # only English is shown: the French and Arabic wordnets are too noisy to quote as glosses
                gl = ["", "", ", ".join(lex["eng"].get(syn, [])[:3])]
                for w in words:
                    tif = bool(re.search("[\u2d30-\u2d7f]", w))
                    e = dict(t=nfc(w) if tif else to_tif(w), l=to_lat(w) if tif else w.lower(), p=syn[-1], v=code, m=[gl])
                    if re.search("[A-Za-z]", e["t"]) or not any(gl): continue
                    support[syn][add(e, "wikt")] = {"wikt", "direct"}
        print(f"wikt     {len(entries) - n:6} entries")

    arabic = collections.defaultdict(set)
    for s, who in support.items():
        for i, p in who.items():
            arabic[i].update(lex["arb"].get(s, ()))        # every possible meaning: the consonants must match too
    find_loans(entries, arabic)
    loans = collections.Counter((e["v"], e["o"][0] if e.get("o") else "", e["o"][2] if e.get("o") else 0) for e in entries)
    print("origins:", {str(k): v for k, v in sorted(loans.items())})

    syns, lexout = [], {c: [] for c in LANGS}
    stats = collections.Counter()
    for s in sorted(support):
        links = [(i, len(p)) for i, p in support[s].items() if len(p) >= 2 or (s, i) in weak]
        if not links: continue
        links.sort(key=lambda x: (x[1] < 2, is_loan(entries[x[0]]), -x[1], rank.get((s, x[0]), 1))); links = links[:MAX_ENTRIES_PER_MEANING]
        k = len(syns)
        syns.append([[i, min(n, 3)] for i, n in links])
        stats["meanings"] += 1; stats["confirmed"] += links[0][1] >= 2
        for c, code in LANGS.items():
            if lex[code].get(s): lexout[c].append([k, lex[code][s][:8]])

    OUT_DIR.mkdir(parents=True, exist_ok=True); (OUT_DIR / "lex").mkdir(exist_ok=True)
    def dump(name, obj):
        (OUT_DIR / name).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    dump("entries.json", [[e["t"], e["l"], e["p"], e["v"], e["s"], e.get("pl", ""), e.get("cs", ""), e["m"], e.get("forms", ""), e.get("o") or 0] for e in entries])
    dump("meanings.json", syns)
    for c in LANGS: dump(f"lex/{c}.json", lexout[c])
    rel, families, rstats = relations(entries)
    families_used = {x[2] for x in rel} - {-1}
    print("synonyms, dialect matches, root families, antonyms, words for loans:", rstats, len(families_used), "roots")
    dump("examples.json", {i: e["ex"] for i, e in enumerate(entries) if e.get("ex")})
    nverbs = 0
    if ENABLED["verbs"]:
        verbs = write_verbs(); nverbs = len(verbs); dump("verbs.json", verbs)
    # verbs of the manual without a full table: shown with the model verb of their pattern (31 = irregular, no model)
    like = {t: [n for n in v["types"] if n <= 30] for t, v in manual_verbs().items() if not (nverbs and t in verbs)} if ENABLED["conj"] else {}
    like = {t: n for t, n in like.items() if n}
    dump("patterns.json", load(ROOT / "data" / "ircam_patterns.json"))
    dump("relations.json", [rel, families, list(verbs) if nverbs else [], like])
    print("entries", len(entries), "| distinct words", len({e["t"] for e in entries}), dict(stats))
    words = {c: len({w.lower() for _, ws in v for w in ws}) for c, v in lexout.items()}
    print("searchable words:", words)

    nsent = 0
    if BUILD_SENTENCES:
        count, out, seen_fr = collections.Counter(), [], set()
        for x in sorted(load(repo("tiwizi") / "data/pairs.json"), key=lambda x: (x["w"], x["id"])):
            if not SENTENCE_WORDS[0] <= x["w"] <= SENTENCE_WORDS[1] or x["fr"] in seen_fr: continue
            toks = set(re.findall(r"[^\W\d_]{3,}", (x["fr"] + " " + x["kab"]).lower()))
            if not any(count[t] < SENTENCES_PER_WORD for t in toks): continue
            count.update(toks); seen_fr.add(x["fr"]); out.append([x["id"], x["kab"], x["fr"]])
            if len(out) >= MAX_SENTENCES: break
        if (ROOT / "data" / "ircam_sentences.csv").exists():                              # Moroccan sentences first; "p" + page of the grammar
            with (ROOT / "data" / "ircam_sentences.csv").open(encoding="utf8", newline="") as f:
                out = [["p" + r["page"], r["latin"], r["french"]] for r in csv.DictReader(f)] + out
        nsent = len(out); dump("sentences.json", out); print("sentences", nsent)
    dump("stats.json", dict(entries=len(entries), distinct=len({e["t"] for e in entries}), sentences=nsent, verbs=nverbs, roots=len(families_used),
                            meanings=stats["meanings"], confirmed=stats["confirmed"], words=words,
                            sources=collections.Counter(e["s"] for e in entries)))

if __name__ == "__main__":
    main()
