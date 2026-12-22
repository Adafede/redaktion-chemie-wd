# Redaktion Chemie Wikidata Warnings Triage & QuickStatements 3.0 Pipeline

> [!NOTE]
> **Archive for transparency.** This repository is an archival snapshot published for transparency and reproducibility of the December 2026 triage of German Wikipedia's [`Wikipedia:Redaktion Chemie/Fehlende Substanzen/Zusatzinformationen`](https://de.wikipedia.org/wiki/Wikipedia:Redaktion_Chemie/Fehlende_Substanzen/Zusatzinformationen) warnings (following up on [`User_talk:AdrianoRutz#Magst_mitarbeiten?`](https://www.wikidata.org/wiki/User_talk:AdrianoRutz#Magst_mitarbeiten?)). It is not actively maintained.

Repeatable Python pipeline for triaging the active `Warnungen` section on German Wikipedia's
[`Wikipedia:Redaktion Chemie/Fehlende Substanzen/Zusatzinformationen`](https://de.wikipedia.org/wiki/Wikipedia:Redaktion_Chemie/Fehlende_Substanzen/Zusatzinformationen).

## Quick Start (`uv`)

Requires Python `>=3.11` and [`uv`](https://docs.astral.sh/uv/) (uses only the Python standard library; no third-party dependencies).

```bash
# Re-run using the cached snapshot (data/snapshot.json + data/pubchem_cache.json)
uv run run_all.py --cached

# Fetch a fresh live snapshot from de.wikipedia.org and Wikidata first
uv run run_all.py --refresh

# Validate any .qs file strictly against QuickStatements 3.0 V1 grammar
uv run qs_utils.py output/*.qs

# Run the standalone end-to-end verification suite
uv run verify_outputs.py

# Optionally point ChemoBot unit tests at a local checkout (or pass --require-chemobot)
CHEMOBOT_SCRIPT=/path/to/ChemoBot/createAdditionalInfoPageForMissingSubstances.py uv run verify_outputs.py
```

## Generated QuickStatements 3.0 Batches (`output/`)

Paste the contents of any `.qs` file into [QuickStatements 3.0](https://qs-dev.toolforge.org/) (**New batch → V1**). All `.qs` files contain **no `#` comment lines** (only trailing `/* edit summary */` comments) and pass strict syntax, live Wikidata existence, idempotency, and `MERGE` safety checks.

| File | Commands | Safety Tier | Contents |
|---|---:|---|---|
| [`output/qs_01_types_add.qs`](output/qs_01_types_add.qs) | 19 | Safe additive | `P31` (and `P279` where missing) for all 10 untyped items, bonus untyped `Q109609524`, and 5 genuinely mistyped items (`Q25378718`, `Q135287700`, `Q6556716`, `Q17054443`, `Q16258933`). |
| [`output/qs_02_types_cleanup.qs`](output/qs_02_types_cleanup.qs) | 7 | Review before run | 4 erroneous `P31` removals (`Q25378718`, `Q6556716`, `Q17054443`, `Q16258933`) + German label fix on `Q15425812` (`3-Hydroxydecansäure`, alias `Myrmicacin`) and `Q27117019` (`3-Hydroxyhexansäure`). |
| [`output/qs_03_cas_add.qs`](output/qs_03_cas_add.qs) | 5 | Safe additive (sourced) | Verified missing CAS additions: `Sanglifehrin A` (`Q27465336`), `malonyl-CoA decarboxylase` (`Q6744534`, IUBMB EC `4.1.1.9`), and 3 non-isotope Einsteinium(II) halides (`EsCl₂`, `EsI₂`, `EsBr₂`). |
| [`output/qs_04_cas_merges.qs`](output/qs_04_cas_merges.qs) | 5 | Review carefully (`MERGE`) | Vetted non-zwitterion exact/stub duplicates (`4-Hydroxynaphthalin-1,3-disulfonsäure`, `Ascladiol`, `Remifentanilsäure`, `Aluminiumselenit`, `Polonium(II)-iodid`), lower QID first, verified no `P6185`/`P1889`/sitelink conflicts. |
| [`output/qs_05a_cas_deprecate.qs`](output/qs_05a_cas_deprecate.qs) | 4 | Review before run (`R-`) | High-confidence wrong-entity CAS deprecations with `P2241: Q51734763` + `P8327`: `MLYCD` gene (`Q18037165`), `Geraniin` flat CID (`Q105133605`), unlabeled `N(2)-phenylacetylglutamine` (`Q27107745`), and `propanenitrile` (`Q107834093`). |
| [`output/qs_05b_cas_zwitterion_optional.qs`](output/qs_05b_cas_zwitterion_optional.qs) | 9 | **Optional** (`R-`) | Optional deprecations of neutral CAS numbers on 9 zwitterion items (pointing via `P8327` to their `P6185`-linked neutral forms). Run only if WikiProject Chemistry confirms preference. |
| [`output/qs_06_p6185_links.qs`](output/qs_06_p6185_links.qs) | 0 | Safe additive | All 9 zwitterion/neutral pairs already have reciprocal `P6185` links on live Wikidata. |
| [`output/qs_all_core.qs`](output/qs_all_core.qs) | 40 | Combined core | Concatenation of `qs_01`, `qs_02`, `qs_03`, `qs_05a`, and `qs_04` (excludes optional `qs_05b`). |

## Companion Reports & Drafts (`output/`)

- [`output/report_types.md`](output/report_types.md) — full breakdown of the 10 untyped items, `Q109609524`, 26 non-gene suspicious types (17 whitelist gaps, 5 Wikidata defects, 4 dewiki/special items), and the `Q15425812` label bug.
- [`output/report_cas.md`](output/report_cas.md) — full triage table for all 95 CAS/other warnings, 6 internal Wikidata `P662`↔`P235` discrepancies, safety exclusions (`Dichlorpentoxid`, `Fumigaclavin C`, `Antiarigenin`, `Es-253`, `TcBr₄`, `Myrmicacin`, `Viscumamid`), and answers to Calle Cool's open threads (`Geraniin`, `cis-9,10-Dihydronaphthalin`, `Neuromedin B`).
- [`output/dewiki_fixes.md`](output/dewiki_fixes.md) — dewiki `Fehlende Substanzen` updates and post-merge QID redirects with exact live wikitext lines.
- [`output/dewiki_gene_to_protein.md`](output/dewiki_gene_to_protein.md) & [`output/dewiki_gene_to_protein.json`](output/dewiki_gene_to_protein.json) — all 53 `Q7187` gene warnings mapped via `P688` to encoded human proteins (UniProt + taxon + species-independent `P279` parent classes) with exact live wikitext lines.
- [`output/dewiki_talk_draft.wikitext`](output/dewiki_talk_draft.wikitext) — ready-to-post German wikitext summary for `Wikipedia Diskussion:Redaktion Chemie/Fehlende Substanzen`.
- [`output/chemobot_pr.patch`](output/chemobot_pr.patch) & [`output/chemobot_pr_description.md`](output/chemobot_pr_description.md) — patch exported from [`Adafede/ChemoBot`](https://github.com/Adafede/ChemoBot/tree/fix/whitelist-and-warning-dedup) branch `fix/whitelist-and-warning-dedup` (commit `a4d5b3a`).

## Scripts

- [`fetch_warnings.py`](fetch_warnings.py) — parses live `Warnungen (...)` section, batch-fetches Wikidata entities + target labels, and provides cached PubChem PUG REST helpers.
- [`qs_utils.py`](qs_utils.py) — QuickStatements 3.0 V1 formatters and strict validator mirroring `wikimediabrasil/quickstatements3/src/core/parsers/v1.py`.
- [`triage_types.py`](triage_types.py) — Workstream 1 (untyped/mistyped items + German label bug).
- [`triage_cas.py`](triage_cas.py) — Workstream 2 (95 CAS/other warnings + PubChem cross-check).
- [`triage_genes.py`](triage_genes.py) — Workstream 4 (53 Gene→Protein mappings + talk draft).
- [`verify_outputs.py`](verify_outputs.py) — syntax, live Wikidata existence/idempotency/`MERGE` safety, 184/184 coverage, and optional `ChemoBot` unit tests.
- [`run_all.py`](run_all.py) — orchestrator running all steps end-to-end.
