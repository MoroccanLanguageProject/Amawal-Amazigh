"""Subject sections (law, mathematics...). Used by build_dictionary.py.

Every word of a book listed in SOURCES joins its section. Other words are chosen by meaning.
An entry joins a section when its meaning belongs to that subject in Princeton WordNet 3.0:
either WordNet files the meaning under the subject, or it is a kind of one of the KINDS below.
"""
import csv, re, urllib.request, zipfile

# ============================== CONFIG ==============================
WORDNET_URL = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/wordnet.zip"
SECTIONS = ["law", "math", "grammar", "school", "media", "computing", "geology", "animals"]
TOPICS = {      # subjects, as word.sense
    "law": "law.2 crime.1 government.? criminal_law.1 civil_law.1 roman_law.1 legislation.1 legislation.2 contract_law.1 case_law.1 military_law.1 law.6",
    "math": "mathematics.1 geometry.1 arithmetic.1 algebra.1 statistics.1 matrix_algebra.1",
    "grammar": "linguistics.1 grammar.1 phonetics.1 phonology.1 historical_linguistics.1 descriptive_linguistics.1",
    "school": "education.1",
    "media": "politics.2 politics.1 television.1 broadcasting.1 broadcasting.2 broadcast_medium.1 publication.4 legislature.1 diplomacy.1 government.1",
    "computing": "computer_science.1 computer.1 programming.2 computer_graphics.1",
    "geology": "geology.1 mineralogy.1 paleontology.1 seismology.1",
    "animals": "zoology.1 ornithology.1 entomology.1",
}
KINDS = {       # everything that is a kind of ...
    "law": "lawyer.1 court.1 crime.1 legal_document.1 judge.1 legal_action.1 criminal.1 law.1 law.2 punishment.1 lawsuit.1 trial.3 judgment.1 legal_right.1 contract.1 prison.1",
    "math": "mathematics.1 polygon.1 triangle.1 angle.1 mathematical_process.1 mathematical_relation.1 mathematical_statement.1 fraction.2 real_number.1 plane_figure.1 solid.3 curve.1 set.2 cardinal_number.1 ordinal_number.1",
    "grammar": "part_of_speech.1 grammatical_category.1 linguistics.1 sentence.1 punctuation.1 syllable.1 linguistic_unit.1 affix.1 grammatical_relation.1 phrase.1 speech_sound.1 dictionary.1 alphabet.1 dialect.1 orthography.1",
    "school": "school.1 school.2 educator.1 student.1 educational_institution.1 course.1 examination.2 test.2 teaching.1 education.1 classroom.1 textbook.1 writing_implement.1 academic_degree.1 school_term.1 blackboard.1 notebook.1 lesson.1 homework.1 curriculum.1 academic_year.1",
    "media": "journalist.1 newspaper.1 press.1 broadcasting.1 broadcaster.1 politician.1 politician.2 political_party.1 election.1 legislature.1 head_of_state.1 diplomat.1 news.1 journalism.1 political_orientation.1 political_system.1 ministry.2 ministry.4 minister.2 magazine.1 vote.1 political_movement.1 parliament.1 citizen.1 autocracy.1 democracy.1",
    "computing": "computer.1 software.1 file.1 computer_network.1 computer_file.1 internet.1 web_site.1 website.1 computer_keyboard.1 peripheral.1 computer_user.1 programmer.1 computer_memory_unit.1 computer_circuit.1 database.1 programming_language.1 electronic_mail.1 computer_screen.1 printer.3 data.1 computer_science.1 password.1",
    "geology": "rock.2 mineral.1 volcano.1 volcano.2 earthquake.1 geological_time.1 fossil.2 earth_science.1 gem.2 sedimentary_rock.1",
    "animals": "animal.1",
}
BLOCKED = {     # English words that usually mean something else ("belt" is not geometry): never enough on their own
    "grammar": "opposite, name, brand, so, new, modern, stem, root, form, loan, signature, mrs, mister, mr, designation, ending, hybrid, term, tense, expression",
    "math": "belt, wedge, turn, fissure, stamp, rainbow, wart, crack, bend, mold, mould, arch, hump, dome, commute, groove, wrinkle, doughnut, rut, meander, notch, crevice, chap, peak, tip, recess, furrow, carousel, crease, crenelle, crenel, incision, lozenge, diamond, operator, snag, bow, bump, swelling, ring, halo, take off, corner, rule, sector, mean, square, quarter, point, minus, concavity, undulation, rational",
    "law": "flight, conclusion, return, bill, act, check, option, kite, hood, draft, stick up, mug, idea, put, runner, torpedo, buy, case, view, accord, opinion, crook, hustle, raider, layabout, plunder, loot, plunderer, looter, pillager, permit, escapee, corrupt, abduct, vote, suffrage, cheque, money order, convention, prohibition, deed, execution, thug, driver's license, whipping, flogging, flagellation, prostitution",
    "school": "pupil, course, quill, primer, an, epi, demonstrator, tutor, instructor, test, academic, lecturer",
    "computing": "net, address, format, alphabet, catalogue, basic, list, menu, save, store, procedure, method, scroll, site, contents, table of contents, spool, command, statement, timetable, enumeration, typewriter, overwrite, file, disk, disc",
    "media": "party, labour, labor, king, layabout, idler, press, assassin, news, civilization, envoy, primary, interrogate, civilian, upheaval, appropriation, send, transmit, independent, freeman, sheet, rag, chancellor, glossy, paper, sovereign, update, congress",
    "animals": "fact of supporting, abdomen of grasshoppers, moans, snitch, gray, grey, giant, needle, marabout, mad, saint, queen, human, human being, humanity, mankind, protrude, manure, manger, feeder, chip, scorpio, tame, voracious, critter, brute, creature, game, prey, pet, male, female, young, baby, mate, fry, imago, head, stray, domestic, racer, mount, mountain, survivor, offspring, chicken out, coward",
    "geology": "twin, twins, soul, person, individual, tremor",
}
KEYWORDS = {    # English glosses that always belong to a section
    "law": "justice, legal, illegal, witness, testimony, jury, accused, plaintiff, defendant, notary, evidence, complaint, tribunal, magistrate, jurisdiction, codification, legality",
    "math": "addition, subtraction, division, multiplication, equation, probability, geometry, algebra, arithmetic, zero, percentage, equality, sum, diameter, perpendicular, parallel, diagonal, polygon, perimeter, calculation, to calculate, to add, to subtract, to multiply, to divide, digit, theorem, cylinder, cone, radius, average",
    "grammar": "conjugation, to conjugate, grammar, linguistic, linguistics, linguist, grammatical, transitive, intransitive, noun phrase, verbal, nominal, diacritic, comma, question mark, full stop, orthography, lexicon, neologism, idiom, translation",
    "school": "student, university, faculty, college, eraser, desk, exercise, diploma, certificate, schoolbag, satchel, school year, dictation, recitation, teaching, headmaster, literacy, kindergarten, primary school, high school, training, learning, scholarship",
    "media": "radio, interview, journalism, editor, reporter, reportage, minister, ministry, president, politics, political, policy, elections, voter, senate, senator, embassy, propaganda, media, press conference, newsletter, advertisement, advertising, coalition, political party, government, communique, manifesto",
    "computing": "keyboard, printer, digital, digitization, computer, computing, hardware, software, programmer, online, download, upload, password, server, browser, database, algorithm, digitize, computerize, computerization, numerical, encoding, informatics",
}
SOURCES = {"tafsut": "math", "gram": "grammar", "media": "media", "geol": "geology", "animal": "animals"}                        # whole sources that belong to one section
LABELS = {"grammar": r"\((n[ée]o\. )?gram\.?\)|\(ling\.?\)", "math": r"\(math[^)]*\)|\(g[ée]om[^)]*\)", "law": r"\((jur|dr)\.?\)|\(law\)", "computing": r"\(inform\.?\)|\(computer[^)]*\)"}
# ====================================================================


BLOCK = {s: {w.strip() for w in BLOCKED.get(s, "").split(",")} for s in SECTIONS}

def wordnet_sections(zip_path):
    """meaning id -> set of sections, and word -> its main meaning for each part of speech"""
    if not zip_path.exists():
        with urllib.request.urlopen(WORDNET_URL, timeout=300) as r: zip_path.write_bytes(r.read())
    z = zipfile.ZipFile(zip_path)
    topic, below, index = {}, {}, {}
    for name, p in (("noun", "n"), ("verb", "v"), ("adj", "a"), ("adv", "r")):
        for line in z.read(f"wordnet/data.{name}").decode("latin1").splitlines():
            if line.startswith(" "): continue
            f = line.split(" | ")[0].split(); me = f"{f[0]}-{p}"; k = 4 + 2 * int(f[3], 16)
            for i in range(int(f[k])):
                sym, off, pos = f[k + 1 + 4 * i], f[k + 2 + 4 * i], f[k + 3 + 4 * i].replace("s", "a")
                if sym == ";c": topic.setdefault(f"{off}-{pos}", set()).add(me)
                if sym in ("~", "~i") and sym != "~i": below.setdefault(me, set()).add(f"{off}-{pos}")
    main = {}
    for name, p in (("noun", "n"), ("verb", "v"), ("adj", "a"), ("adv", "r")):
        for line in z.read(f"wordnet/index.{name}").decode("latin1").splitlines():
            if line.startswith(" "): continue
            f = line.split(); offs = [f"{o}-{p}" for o in f if re.fullmatch(r"\d{8}", o)]
            main.setdefault(f[0].replace("_", " "), set()).add(offs[0])          # senses are listed by frequency
            if p == "n": index[f[0]] = offs
    def ids(text):
        for item in text.split():
            word, _, n = item.rpartition(".")
            if n.isdigit() and word in index and len(index[word]) >= int(n): yield index[word][int(n) - 1]
            elif n.isdigit(): print("  no such WordNet sense:", item)
    out = {}
    for sec in SECTIONS:
        for t in ids(TOPICS[sec]):
            for m in topic.get(t, ()): out.setdefault(m, set()).add(sec)
        todo = list(ids(KINDS[sec])); seen = set()
        while todo:
            m = todo.pop()
            if m in seen: continue
            seen.add(m); out.setdefault(m, set()).add(sec); todo += below.get(m, ())
    return out, main


def classify(entries, enhits, zip_path, fixes):
    """section -> {entry number: sense number}. The subject meaning must be the main meaning of the English word,
    or be reached by two different English words."""
    out = {s: {} for s in SECTIONS}
    sections, main = wordnet_sections(zip_path)
    for (syn, i), (sense, words) in enhits.items():
        if syn not in sections: continue
        for s in sections[syn]:
            good = words - BLOCK[s]
            if good and (len(good) >= 2 or any(syn in main.get(w, ()) for w in good)): out[s][i] = min(sense, out[s].get(i, 99))
    byword = {}
    for i, e in enumerate(entries):
        byword.setdefault(e["l"].lower(), []).append(i)
        for src, sense in {**e.get("also", {}), e["s"]: 0}.items():
            if src in SOURCES: out[SOURCES[src]][i] = min(sense, out[SOURCES[src]].get(i, 99))
        for s, words in KEYWORDS.items():
            for j, m in enumerate(e["m"]):
                if {re.sub(r"\([^)]*\)", "", g).strip().lower() for g in re.split("[,;]", m[2])} & {w.strip() for w in words.split(",")} \
                   and not re.search(r"\beye\b|œil", " ".join(m)): out[s].setdefault(i, j)
        for s, pat in LABELS.items():
            for j, m in enumerate(e["m"]):
                if any(re.search(pat, g, re.I) for g in m): out[s].setdefault(i, j)
    if fixes.exists():
        for r in csv.DictReader(fixes.open(encoding="utf8")):
            for i in byword.get(r["word"].strip().lower(), ()):
                if r["action"].strip() == "add": out[r["section"].strip()].setdefault(i, 0)
                else: out[r["section"].strip()].pop(i, None)
    return out
