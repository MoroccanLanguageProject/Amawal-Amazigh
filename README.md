# ⴰⵎⴰⵡⴰⵍ · Amawal

A free, non-commercial Tamazight dictionary. Search in 20 languages and get Tamazight in Tifinagh and Latin script, or search in Tamazight and get the other languages.

French, Arabic and English are the pivot languages. All links are computed in advance, so the site is static: no server, no API key.

## Publish on GitHub Pages

1. Create a public repository and open **Settings > Pages**. Under **Source**, choose **GitHub Actions**.
2. Push this folder to the `main` branch, including the hidden `.github` folder. The site goes online by itself.
3. Open **Actions > Site > Run workflow**. This rebuilds the data on GitHub and adds the Wiktionary entries for Tarifit, Tashelhit and Central Atlas.

## Run locally

    python -m http.server 8000 -d docs

## Rebuild or add sources

    python scripts/build_dictionary.py

All settings are at the top of the script. To add a source, write one `src_<name>()` function that yields entries, then add its name to `ENABLED`, `REPOS`, `VARIETY` and the loop in `main()`.

Two supported sources are switched off because they need the rights holder's permission: `oulhaj` (English-Tashelhit) and `dallet` (Kabyle-French).

## Licences

The code is MIT. The data keeps its sources' licences, listed in `docs/sources.html`.
