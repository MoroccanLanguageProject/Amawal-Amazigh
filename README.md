![Agaraw n wawal amazigh, ⴰⴳⴰⵔⴰⵡ ⵏ ⵡⴰⵡⴰⵍ ⴰⵎⴰⵣⵉⵖ](docs/img/banner.jpg)

# Agaraw n wawal amazigh

A free, open-source Tamazight dictionary. Search in 20 languages and get Tamazight in Tifinagh and Latin script, or search in Tamazight and get the other languages.

### **[Open the dictionary](https://moroccanlanguageproject.github.io/Amawal-Amazigh/)**

![Searching the German word Wasser gives aman in Tifinagh and Latin](images/search-german.png)

## How to use it

### From another language to Tamazight

1. Choose your language in the list.
2. Type a word and press **Search**.

Try [eau](https://moroccanlanguageproject.github.io/Amawal-Amazigh/#l=fr&d=&q=eau), [ماء](https://moroccanlanguageproject.github.io/Amawal-Amazigh/#l=ar&d=&q=%D9%85%D8%A7%D8%A1), [house](https://moroccanlanguageproject.github.io/Amawal-Amazigh/#l=en&d=&q=house), [Hund](https://moroccanlanguageproject.github.io/Amawal-Amazigh/#l=de&d=&q=Hund) or [水](https://moroccanlanguageproject.github.io/Amawal-Amazigh/#l=ja&d=&q=%E6%B0%B4).

Languages: French, Arabic, English, Chinese, Japanese, Korean, Spanish, Italian, German, Russian, Portuguese, Dutch, Catalan, Polish, Swedish, Norwegian, Farsi, Hindi, Malay and Indonesian.

### From Tamazight to another language

Press the ⇄ button to swap direction, then type in Tifinagh or Latin. Typing Tifinagh swaps the direction for you.

You don't need special letters. These all find the same word: `ⵜⴰⵎⵖⴰⵔⵜ`, `tamɣart`, `tamghart`.

No Tifinagh keyboard? Press the **ⵣ** button next to the search box. It opens an on-screen keyboard that works by touch or mouse. While it is open, your computer keyboard types Tifinagh too: `a` gives ⴰ, `v` ⵖ, `o` ⵄ, `p` ⵃ, and Shift with `d r s t z` gives ⴹ ⵕ ⵚ ⵟ ⵥ.

In Tifinagh, the silent ⴻ is written only between two identical consonants (ⴰⴽⵔⴻⵔ), as in the IRCAM dictionary. You can type it or leave it out.

| You can type | For |
|---|---|
| `gh` | ɣ ⵖ |
| `kh` | x ⵅ |
| `ch` or `sh` | c ⵛ |
| `ou` | u ⵓ |
| `3` | ɛ ⵄ |
| `7` or `h` | ḥ ⵃ |
| `9` | q ⵇ |

A conjugated verb works too: [uzzlɣ](https://moroccanlanguageproject.github.io/Amawal-Amazigh/#l=fr&d=z&q=uzzl%C9%A3) leads to *azzl*, "to run".

### Reading a result

![The verb kcm with its synonyms, other dialects, root family and conjugation](images/word-kcm.png)

![The verb rwel with synonyms, opposites, root family and examples](images/word-rwel.png)

| On the page | Meaning |
|---|---|
| **Cross-checked** | At least two of French, Arabic and English agree, or Wiktionary lists the word |
| **Opposites**, **Examples** | Opposites come from Ali Amaniss, examples from Ali Amaniss and Bennasser Oussikoum, for Central words. Examples are translated into French |
| **partly automatic** | Some English or Arabic translations of the Ayt Wirra words were made by a machine and checked against WordNet |
| **from Arabic**, **perhaps from Arabic** | A loan recorded by the source, or one guessed from form and meaning |
| **Words not marked as borrowed** | For a loan, other words with the same meaning, its own dialect first |
| **Synonyms** | Words with the same meaning, grouped by sense |
| **In other dialects** | The same meaning in the North (Agafa), Centre (Ammas), South (Iffus) or in Kabyle |
| **Same root** | Words sharing consonants and a related meaning. Roots of Central words come from Ali Amaniss. Click any word to open it |
| **Conjugation** | Full verb table in both scripts |

Most synonyms and roots, and all cross-checks, are computed automatically. No linguist has reviewed them, so mistakes remain. Please [report wrong entries](https://github.com/MoroccanLanguageProject/Amawal-Amazigh/issues).

### Listen to a word

Tap the sound button next to a word. The first time, the app downloads the sounds, about 5 MB. After that it also works without internet. Each word is put together on your device from its Tifinagh letters, and no word is stored. It is a computer voice, so it can make mistakes.

The sounds come from recordings of a real Arabic speaker, the AR1 set, joined by the open source program MBROLA. They include ⵄ, ⵃ, ⵅ, ⵇ, ⵖ and the heavy letters, as well as ⴳ and ⵊ. ⵥ does not exist in Arabic, so it is made from z with dark vowels. The reading rules are in [`docs/voice-worker.js`](docs/voice-worker.js).

[`scripts/voice`](scripts/voice) also holds the scripts that train a voice from recordings. The app does not use them now; they are kept for a future voice.

### Borrowed words

Borrowed words are left out of search results automatically, including those marked "perhaps". If you type a borrowed word itself, you still find it, with its origin and other words for the same meaning. They all stay in the data files. To show them again, set `HIDE_LOANS` to `false` at the top of `docs/app.js`.

To correct an origin, add a line to [`data/corrections.csv`](data/corrections.csv): the word in Latin script, the dialect (`zgh tzm shi rif kab`, or `all`), the origin (`ar es fr la tr`, `loan` if unknown, or `amazigh`) and the source word if you know it. Corrections always win. Many loans are still unmarked, mostly in Tashelhit, Central Atlas and Standard Moroccan.

### Install it on a phone

The dictionary can be installed like an app. It then has its own icon and works without internet.

- **Android:** open the site in Chrome and press **Install**, or choose **Install app** in the menu.
- **iPhone, iPad:** open the site in Safari, tap **Share**, then **Add to Home Screen**.

Open it once with internet and leave it open until it says it is ready. Updates arrive by themselves: only the changed files are downloaded.

### Names of the dialects

Dialects are named by their place in Morocco.

| Name | Place | Also called | Code in the data |
|---|---|---|---|
| Tamaziɣt n ugafa (Agafa), ⵜⴰⵎⴰⵣⵉⵖⵜ ⵏ ⵓⴳⴰⴼⴰ | Northern | Tarifit | `rif` |
| Tamaziɣt n wammas (Ammas), ⵜⴰⵎⴰⵣⵉⵖⵜ ⵏ ⵡⴰⵎⵎⴰⵙ | Central | Tamazight of the Atlas | `tzm` |
| Tamaziɣt n iffus (Iffus), ⵜⴰⵎⴰⵣⵉⵖⵜ ⵏ ⵉⴼⴼⵓⵙ | Southern | Tashelhit | `shi` |

### Link to a word

    https://moroccanlanguageproject.github.io/Amawal-Amazigh/#l=LANGUAGE&d=&q=WORD

`l` is the language code (`fr ar en zh ja ko es it de ru pt nl ca pl sv no fa hi ms id`). Use `d=z` to search from Tamazight.

## Use the data

Everything is plain JSON in [`docs/data`](docs/data).

| File | Content |
|---|---|
| `entries.json` | One row per word: Tifinagh, Latin, part of speech, variety, source, plural, construct state, senses as `[French, Arabic, English]`, verb forms when known, then origin as `[language, source word, certainty]`, or 0 |
| `meanings.json` | For each meaning, a list of `[entry number, confidence]`. Confidence 1 means one pivot language supports the link, 2 or 3 is cross-checked |
| `lex/<language>.json` | `[meaning number, [words]]` for each language |
| `relations.json` | For each entry: synonyms, dialect matches, root family, opposites, words for a loan. Then the root families |
| `examples.json` | Central examples with French translation, by entry number |
| `verbs.json` | Conjugation tables |
| `patterns.json` | The 30 model verbs of IRCAM's conjugation manual, used for verbs without a table of their own |
| `sentences.json` | Example sentences with French translation: Moroccan ones from the *Nouvelle grammaire* (`p` + page), then Kabyle ones (Tatoeba number) |

```python
import json
entries = json.load(open("docs/data/entries.json", encoding="utf8"))
for tifinagh, latin, pos, variety, source, plural, construct, senses, forms, origin in entries:
    if latin == "kcm":
        print(tifinagh, variety, senses)
```

## Run it on your computer

After changing a file in `docs`, run `python scripts/build_app.py`, or installed apps will not see the change. GitHub does it for you when you push.

    git clone https://github.com/MoroccanLanguageProject/Amawal-Amazigh
    cd Amawal-Amazigh
    python -m http.server 8000 -d docs

Then open `http://localhost:8000`.

## Rebuild or add sources

    python scripts/build_dictionary.py

It needs Python 3.10+ and git. All settings are at the top of the script. To add a source, write one `src_<name>()` function that yields entries, then add its name to `ENABLED`, `VARIETY`, `REPOS` (if it comes from GitHub) and the loop in `main()`.

GitHub also rebuilds the data when that script changes, or from **Actions > Rebuild dictionary > Run workflow**. GitHub Pages publishes the `/docs` folder of `main`.

`data/amaniss.json` comes from the PDF of the book, read by `scripts/import_amaniss.py`. The PDF itself is not in the repository.

`data/ircam_grammar.csv`, `data/ircam_media.csv` and `data/ircam_geology.csv` hold the three IRCAM vocabularies, one word per line. `data/ircam_verbs.csv` lists the verbs of IRCAM's conjugation manual with their pattern number, `data/ircam_patterns.json` holds the table of the model verb of each pattern, and `data/ircam_new_grammar.csv` holds words of IRCAM's *Nouvelle grammaire*, with its example sentences in `data/ircam_sentences.csv`. `data/animals.csv` holds the animal lexicon, and `data/ayt_wirra.csv` the Ayt Wirra dictionary, one meaning per line. To correct a word, edit its line; the dictionary rebuilds by itself. In `borrowed_from`, `fr:zinc` means the book records the borrowing and `fr?:film` means it was judged from the form.

## Licences

The code is [MIT](LICENSE). The data is not covered by MIT: each source keeps its own licence, and some allow non-commercial use only. The IRCAM (general dictionary, grammar, media and geology vocabularies, conjugation manual and *Nouvelle grammaire*), Oussous/Tawalt (animal lexicon), Oussikoum (Ayt Wirra dictionary), Amaniss, Oulhaj and Dallet data are included with permission, and must be credited. See the [list of sources](SOURCES.md) before you reuse it.

The voice has its own licences: the MBROLA program is under AGPL 3.0, and the AR1 sounds are free to use and copy with MBROLA but may not be sold. See [`docs/voice/LICENSE.txt`](docs/voice/LICENSE.txt).
