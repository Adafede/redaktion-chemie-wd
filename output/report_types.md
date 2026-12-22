# Workstream 1 Report: Untyped & Non-Gene Suspicious-Type Warnings

Generated from `Wikipedia:Redaktion Chemie/Fehlende Substanzen/Zusatzinformationen` (`Warnungen (184)`, snapshot `2026-12-22T19:19:26.862823+00:00`).

## Summary

- **Untyped items (`no_type`)**: 10 (plus bonus untyped item `Q109609524` from duplicate-CAS warnings)
- **Non-gene suspicious-type items (`suspicious_type_other`)**: 26
  - ChemoBot whitelist gaps (valid Wikidata types, fixed in PR): **17**
  - Genuine Wikidata typing defects (fixed via QS3): **5**
  - dewiki mapping / special items (manual decision): **4**
- **Pure additive batch**: [`qs_01_types_add.qs`](qs_01_types_add.qs) — **19 commands** (validator: `OK`)
- **Cleanup & label-fix batch**: [`qs_02_types_cleanup.qs`](qs_02_types_cleanup.qs) — **7 commands** (validator: `OK`)

- [Open `qs_01_types_add.qs` directly in QuickStatements 3.0](https://qs-dev.toolforge.org/batch/new?v1=Q6593447%7CP31%7CQ47154513%20%2F%2A%20add%20structural%20class%20of%20chemical%20entities%20%28P31%29%20for%20Purine%20analogue%20%2A%2F%7C%7CQ1445686%7CP31%7CQ47154513%20%2F%2A%20add%20structural%20class%20of%20chemical%20entities%20%28P31%29%20for%20ketolides%20%2A%2F%7C%7CQ1812439%7CP31%7CQ119896085%20%2F%2A%20add%20type%20of%20polymer%20%28P31%29%20for%20vinyl%20polymer%20%2A%2F%7C%7CQ17145134%7CP31%7CQ56256173%20%2F%2A%20add%20functional%20chemical%20class%20%28P31%29%20for%20Shibasaki%20catalysts%20%2A%2F%7C%7CQ17145134%7CP279%7CQ238156%20%2F%2A%20add%20subclass%20of%20coordination%20complex%20%28P279%29%20%2A%2F%7C%7CQ17145134%7CP279%7CQ12385831%20%2F%2A%20add%20subclass%20of%20catalyst%20%28P279%29%20%2A%2F%7C%7CQ50430332%7CP31%7CQ56256173%20%2F%2A%20add%20functional%20chemical%20class%20%28P31%29%20for%20complement%20inactivating%20agents%20%2A%2F%7C%7CQ4774757%7CP31%7CQ2585617%20%2F%2A%20add%20drug%20class%20%28P31%29%20for%20antigonadotropin%20%2A%2F%7C%7CQ139674632%7CP31%7CQ47154513%20%2F%2A%20add%20structural%20class%20of%20chemical%20entities%20%28P31%29%20for%20Orphine%20%2A%2F%7C%7CQ42807558%7CP31%7CQ119896085%20%2F%2A%20add%20type%20of%20polymer%20%28P31%29%20for%20powdered%20cellulose%20%2A%2F%7C%7CQ76388875%7CP31%7CQ47154513%20%2F%2A%20add%20structural%20class%20of%20chemical%20entities%20%28P31%29%20for%20dimethylamines%20%2A%2F%7C%7CQ50430428%7CP31%7CQ56256173%20%2F%2A%20add%20functional%20chemical%20class%20%28P31%29%20for%20P2X%20receptor%20antagonists%20%2A%2F%7C%7CQ109609524%7CP31%7CQ113145171%20%2F%2A%20add%20type%20of%20chemical%20entity%20%28P31%29%20for%20Antimony%28III%29%20oxide%20hydroxide%20nitrate%20%2A%2F%7C%7CQ25378718%7CP31%7CQ2585617%20%2F%2A%20add%20drug%20class%20%28P31%29%20replacing%20ChEBI%20Ontology%20term%20%2A%2F%7C%7CQ135287700%7CP31%7CQ59199015%20%2F%2A%20add%20group%20of%20stereoisomers%20%28P31%29%20for%20Ketamir-2%20%281%20undefined%20stereocenter%29%20%2A%2F%7C%7CQ6556716%7CP31%7CQ56256173%20%2F%2A%20add%20functional%20chemical%20class%20%28P31%29%20for%20Lipokine%20%2A%2F%7C%7CQ6556716%7CP279%7CQ11364%20%2F%2A%20move%20hormone%20from%20P31%20to%20P279%20%28subclass%20of%20hormone%29%20%2A%2F%7C%7CQ17054443%7CP31%7CQ56256173%20%2F%2A%20add%20functional%20chemical%20class%20%28P31%29%20for%20Glycosyl%20donor%20%2A%2F%7C%7CQ16258933%7CP31%7CQ56256173%20%2F%2A%20add%20functional%20chemical%20class%20%28P31%29%20for%20Glycosyl%20acceptor%20%2A%2F)
- [Open `qs_02_types_cleanup.qs` directly in QuickStatements 3.0](https://qs-dev.toolforge.org/batch/new?v1=-Q25378718%7CP31%7CQ41014950%20%2F%2A%20remove%20meta-class%20ChEBI%20Ontology%20term%20%28P31%29%20%2A%2F%7C%7C-Q6556716%7CP31%7CQ11364%20%2F%2A%20remove%20hormone%20from%20P31%3B%20Lipokine%20is%20a%20class%20of%20hormones%20%2A%2F%7C%7C-Q17054443%7CP31%7CQ14860489%20%2F%2A%20remove%20molecular%20function%20%28P31%29%3B%20chemical%20role%20class%20%2A%2F%7C%7C-Q16258933%7CP31%7CQ14860489%20%2F%2A%20remove%20molecular%20function%20%28P31%29%3B%20chemical%20role%20class%20%2A%2F%7C%7CQ15425812%7CLde%7C%223-Hydroxydecans%C3%A4ure%22%20%2F%2A%20fix%20wrong%20de%20label%20%28C10H20O3%20is%20decanoic%2C%20not%20hexanoic%29%20%2A%2F%7C%7CQ15425812%7CAde%7C%22Myrmicacin%22%20%2F%2A%20add%20common%20German%20synonym%20alias%20%2A%2F%7C%7CQ27117019%7CLde%7C%223-Hydroxyhexans%C3%A4ure%22%20%2F%2A%20add%20de%20label%20for%203-hydroxyhexanoic%20acid%20%28C6H12O3%29%20%2A%2F)

## 1. Untyped Items (`P31` Missing) + Bonus `Q109609524`

| dewiki Article(s) | QID | Label (en / de) | Current `P279` | Proposed `P31` / `P279` | Rationale |
|---|---|---|---|---|---|
| [[Purinanaloga]] / [[Purinanalogon]] | [`Q6593447`](https://www.wikidata.org/wiki/Q6593447) | Purine analogue / Purine analogue | `Q50429865` (antimetabolite) | `P31`→`Q47154513` | Has P279: Q50429865 (antimetabolite). 11 interwiki links; structural chemical class. |
| [[Ketolid]] | [`Q1445686`](https://www.wikidata.org/wiki/Q1445686) | ketolides / Ketolid | `Q422687` (macrolides) | `P31`→`Q47154513` | Has P279: Q422687 (macrolides) and MeSH P486. Structural chemical class. |
| [[Vinylpolymere]] | [`Q1812439`](https://www.wikidata.org/wiki/Q1812439) | vinyl polymer / Vinylpolymer | `Q99600509` (organic polymer) | `P31`→`Q119896085` | Has P279: Q99600509 (organic polymer). Matches Q80294 (cellulose) typing. |
| [[Shibasaki-Katalysator]] | [`Q17145134`](https://www.wikidata.org/wiki/Q17145134) | Shibasaki catalysts / Shibasaki-Katalysator | — | `P31`→`Q56256173`, `P279`→`Q238156`, `P279`→`Q12385831` | Only untyped item also lacking P279. Hetero-bimetallic coordination complex asymmetric catalysts [Ln(binol)3(M)3]. |
| [[Komplementinhibitor]] | [`Q50430332`](https://www.wikidata.org/wiki/Q50430332) | complement inactivating agents / Komplementinhibitor | `Q249619` (immunosuppressive drug) | `P31`→`Q56256173` | Has P279: Q249619 (immunosuppressive drug) and MeSH P486. Functional class. |
| [[Antigonadotrop]] | [`Q4774757`](https://www.wikidata.org/wiki/Q4774757) | antigonadotropin / Antigonadotrop | `Q12140` (medication) | `P31`→`Q2585617` | Has P279: Q12140 (medication). Pharmacological drug class. |
| [[Orphine]] | [`Q139674632`](https://www.wikidata.org/wiki/Q139674632) | Orphine / Orphine | `Q427523` (opioid) | `P31`→`Q47154513` | Has P279: Q427523 (opioid). Class of synthetic opioids. |
| [[Cellulosepulver]] | [`Q42807558`](https://www.wikidata.org/wiki/Q42807558) | powdered cellulose / Cellulosepulver | `Q80294` (cellulose) | `P31`→`Q119896085` | Has P279: Q80294 (cellulose) and E460ii (P628). Matches Q80294 (cellulose) which uses P31: Q119896085. |
| [[Dimethylamine]] | [`Q76388875`](https://www.wikidata.org/wiki/Q76388875) | dimethylamines / Dimethylamine | `Q17189838` (methylamine) | `P31`→`Q47154513` | Has P279: Q17189838 (methylamine) and MeSH P486. Structural class of derivatives. |
| [[P2X-Antagonist]] | [`Q50430428`](https://www.wikidata.org/wiki/Q50430428) | Purinergic P2X Receptor Antagonists / P2X-Antagonist | `Q50430427` (purinergic P2 receptor antagonists) | `P31`→`Q56256173` | Has P279: Q50430427 (purinergic P2 receptor antagonists) and MeSH P486. Functional class. |
| *(from [[Antimon(III)-nitrat]] dup CAS)* | [`Q109609524`](https://www.wikidata.org/wiki/Q109609524) | Antimony(III) oxide hydroxide nitrate / Antimony(III) oxide hydroxide nitrate | `Q11173` (chemical compound) | `P31`→`Q113145171` | Found inside duplicate-CAS warning for Antimon(III)-nitrat (20328-96-5). Has P279: Q11173 but no P31. |

## 2a. Non-Gene Suspicious Types — ChemoBot Whitelist Gaps (No Wikidata Edit Needed)

These items carry valid WikiProject Chemistry `P31` values that were missing from `ChemoBot`'s hardcoded whitelist and are addressed by the `rcp01/ChemoBot` PR.

| dewiki Article | QID | Current `P31` | Proposed Whitelist Label |
|---|---|---|---|
| [[Progerin]] | [`Q7248344`](https://www.wikidata.org/wiki/Q7248344) | `Q609809` (protein isoform) | `Q609809` (protein isoform) |
| [[Arsenozucker]] | [`Q3623978`](https://www.wikidata.org/wiki/Q3623978) | `Q74892521` (imprecise class of chemical entities) | `Q74892521` (imprecise class of chemical entities) |
| [[Günzburgs Reagenz]] | [`Q142380967`](https://www.wikidata.org/wiki/Q142380967) | `Q1962961` (Nachweisreagenz) | `Q1962961` (analytical reagent (Nachweisreagenz)) |
| [[Magnalium]] | [`Q2347937`](https://www.wikidata.org/wiki/Q2347937) | `Q447725` (aluminium alloy) | `Q447725` (aluminium alloy) |
| [[MAb114]] | [`Q59554781`](https://www.wikidata.org/wiki/Q59554781) | `Q422248` (monoclonal antibody) | `Q422248` (monoclonal antibody) |
| [[Ferrobor]] | [`Q12165627`](https://www.wikidata.org/wiki/Q12165627) | `Q907347` (ferroalloy) | `Q907347` (ferroalloy) |
| [[Tert-Butyldiphenylsilylgruppe]] | [`Q378903`](https://www.wikidata.org/wiki/Q378903) | `Q141501897` (type of chemical group) | `Q141501897` (type of chemical group) |
| [[Methylendioxygruppe]] | [`Q6823980`](https://www.wikidata.org/wiki/Q6823980) | `Q141501897` (type of chemical group) | `Q141501897` (type of chemical group) |
| [[Propenylgruppe]] | [`Q7250162`](https://www.wikidata.org/wiki/Q7250162) | `Q141501962` (class of chemical groups) | `Q141501962` (class of chemical groups) |
| [[Aminomethylgruppe]] | [`Q62021566`](https://www.wikidata.org/wiki/Q62021566) | `Q141501897` (type of chemical group) | `Q141501897` (type of chemical group) |
| [[Calcium-aktivierter Kaliumkanal]] | [`Q5018801`](https://www.wikidata.org/wiki/Q5018801) | `Q68461428` (transmembrane transport protein superfamily) | `Q68461428` (transmembrane transport protein superfamily) |
| [[Mesitylgruppe]] | [`Q1898549`](https://www.wikidata.org/wiki/Q1898549) | `Q141501897` (type of chemical group) | `Q141501897` (type of chemical group) |
| [[Nesosubsilikate]] | [`Q3347220`](https://www.wikidata.org/wiki/Q3347220) | `Q1936581` (mineral group) | `Q1936581` (mineral group) |
| [[Dimethylallylgruppe]] | [`Q10353601`](https://www.wikidata.org/wiki/Q10353601) | `Q141501897` (type of chemical group) | `Q141501897` (type of chemical group) |
| [[Garancin]] | [`Q2619241`](https://www.wikidata.org/wiki/Q2619241) | `Q911922` (colourant) | `Q911922` (colourant) |
| [[Mirvetuximab]] | [`Q115288717`](https://www.wikidata.org/wiki/Q115288717) | `Q422248` (monoclonal antibody) | `Q422248` (monoclonal antibody) |
| [[Allport-Cocking-Reagenz]] | [`Q141663153`](https://www.wikidata.org/wiki/Q141663153) | `Q1962961` (Nachweisreagenz) | `Q1962961` (analytical reagent (Nachweisreagenz)) |

## 2b. Non-Gene Suspicious Types — Wikidata Typing Defects (Fixed in QS3)

| dewiki Article | QID | Current `P31` | Additions (`qs_01`) | Removals (`qs_02`) | Rationale |
|---|---|---|---|---|---|
| [[HCV-Proteaseinhibitor]] | [`Q25378718`](https://www.wikidata.org/wiki/Q25378718) | `Q41014950` (ChEBI Ontology term) | `P31`→`Q2585617` | -`P31`→`Q41014950` | NS3/4A inhibitors — class of HCV drugs, currently mistyped as Q41014950 (ChEBI Ontology term). |
| [[Glycosyldonor]] | [`Q17054443`](https://www.wikidata.org/wiki/Q17054443) | `Q14860489` (molecular function) | `P31`→`Q56256173` | -`P31`→`Q14860489` | Glycosyl donors are a functional class of chemical entities, not a GO molecular function. |
| [[Glycosylakzeptor]] | [`Q16258933`](https://www.wikidata.org/wiki/Q16258933) | `Q14860489` (molecular function) | `P31`→`Q56256173` | -`P31`→`Q14860489` | Glycosyl acceptors are a functional class of chemical entities, not a GO molecular function. |
| [[Lipokine]] | [`Q6556716`](https://www.wikidata.org/wiki/Q6556716) | `Q11364` (hormone) | `P31`→`Q56256173`, `P279`→`Q11364` | -`P31`→`Q11364` | Lipokines are a class of lipid hormones, not a single hormone instance. |
| [[Ketamir]] | [`Q135287700`](https://www.wikidata.org/wiki/Q135287700) | `Q5421154` (experimental drug) | `P31`→`Q59199015` | — | Ketamir-2 (enwiki, PubChem CID 172323799: DefinedAtomStereoCount=0, UndefinedAtomStereoCount=1). Keeps valid P31: Q5421154 (experimental drug). |

## 2c. Non-Gene Suspicious Types — dewiki Mapping / Special Items (Manual Review)

| dewiki Article | QID | Current `P31` | Notes / Recommendation |
|---|---|---|---|
| [[Ethanolamide]] | [`Q5403028`](https://www.wikidata.org/wiki/Q5403028) | `Q21286738` (Wikimedia permanent duplicate item) | Permanent Wikimedia duplicate item (`Q21286738`). Check proper chemical class `Q6951350` (*N-acylethanolamine*) and consider updating the dewiki `Fehlende Substanzen` link. |
| [[Dichlornitrobenzole]] | [`Q55643808`](https://www.wikidata.org/wiki/Q55643808) | `Q15623926` (Wikimedia set index article) | Wikimedia set index article (`Q15623926`) for dichloronitrobenzene isomers. Keep on dewiki Stoffgruppen/Begriffsklärung or link individual isomers instead of expecting a chemical P31. |
| [[Chlorbenzonitrile]] | [`Q110210066`](https://www.wikidata.org/wiki/Q110210066) | `Q4167410` (Wikimedia disambiguation page) | Wikimedia disambiguation page (`Q4167410`) for chlorobenzonitrile isomers. Needs a proper chemical-group item (or isomer split) rather than changing P31. |
| [[Andropin]] | [`Q59250860`](https://www.wikidata.org/wiki/Q59250860) | `Q81408532` (protein family obsoleted in InterPro) | Obsoleted InterPro protein family (`Q81408532`) carrying CAS `133425-01-1`. Needs manual domain verification whether Andropin should be typed as protein/peptide (`Q8054`/`Q17339814`) or redirected/replaced on dewiki. |

> Verified alternative for `Q5403028` (*Ethanolamide*): [`Q6951350`](https://www.wikidata.org/wiki/Q6951350) (`N-acylethanolamine` / `N-acylethanolamine`, P31: `Q47154513`, 7 sitelinks).

## 3. German Label Bug Found (`3-Hydroxyhexansäure` / `Myrmicacin`)

- [`Q15425812`](https://www.wikidata.org/wiki/Q15425812) is **3-hydroxydecanoic acid** (`C₁₀H₂₀O₃`, PubChem CID `26612`, CAS `14292-26-3`, InChIKey `FYSSBMZUBSBFJL-UHFFFAOYSA-N`, enwiki: *Myrmicacin*), but currently has the **wrong German label** `3-Hydroxyhexansäure`! Fixed in `qs_02_types_cleanup.qs` → `3-Hydroxydecansäure` + alias `Myrmicacin`.
- [`Q27117019`](https://www.wikidata.org/wiki/Q27117019) is the actual **3-hydroxyhexanoic acid** (`C₆H₁₂O₃`, PubChem CID `151492`, CAS `10191-24-9`, InChIKey `HPMGFDVTYHWBAG-UHFFFAOYSA-N`), with German label currently `(missing)`. Added in `qs_02_types_cleanup.qs` → `3-Hydroxyhexansäure`.
- **Duplicate/stereoisomer note on CAS `33044-91-6`**: [`Q138337997`](https://www.wikidata.org/wiki/Q138337997) (*Myrmicacin*, P31: `Q113145171`, CAS: `33044-91-6`, CID: `26612`) carries CAS `33044-91-6` with the same flat InChIKey `FYSSBMZUBSBFJL-UHFFFAOYSA-N`. PubChem lists both `14292-26-3` and `33044-91-6` as synonyms of CID `26612`, so **do not auto-merge** until a chemist confirms whether `33044-91-6` represents the `(R)`-enantiomer (natural myrmicacin) vs. the unspecified racemate.
