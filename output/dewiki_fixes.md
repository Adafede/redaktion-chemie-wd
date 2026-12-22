# dewiki Fixes (`Wikipedia:Redaktion Chemie/Fehlende Substanzen`)

Generated from `Wikipedia:Redaktion Chemie/Fehlende Substanzen/Zusatzinformationen` (`Warnungen (184)`, snapshot `2026-12-22T19:19:26.862823+00:00`).

## Items Requiring dewiki Updates (or Review After Wikidata QS3 Batches)

| dewiki Article(s) | Current QID | CAS | Action / Reason | Live Wikitext Line |
|---|---|---|---|---|
| [[Convallatoxin]] | [`Q2996215`](https://www.wikidata.org/wiki/Q2996215) | 508-75-8 | German Wikipedia article [[Convallatoxin]] already exists; remove from `Fehlende Substanzen` or verify redirect. | *(not matched)* |
| [[Mangan(II)-oxalat]] / [[Manganoxalat]] | [`Q18211759`](https://www.wikidata.org/wiki/Q18211759) | 12063-10-4 | CAS `12063-10-4` belongs to `Fe₂MnO₄` (`Q83019753`), NOT manganese(II) oxalate (`Q18211759`, correct CAS `640-67-5`). | `[[Mangan(II)-oxalat]] (640-67-5, [[:d:Q18211759|wd]]) -` ; `[[Manganoxalat]] (12063-10-4, [[:d:Q18211759|wd]]) -` |
| [[2-(4-Hydroxyphenyl)propionitril]] | [`Q107834093`](https://www.wikidata.org/wiki/Q107834093) | 21850-61-3 | CAS `51234-22-1` belongs to `2-(4-hydroxy-3-nitrophenyl)butanenitrile` (`Q82947718`); dewiki title says `propionitril` — check whether the article actually meant `propanenitrile` (different CAS) or `butanenitrile`. | `[[2-(4-Hydroxyphenyl)propionitril]] (21850-61-3, [[:d:Q107834093|wd]]) -` |
| [[7-Aminocephalosporansäure]] | [`Q4642864`](https://www.wikidata.org/wiki/Q4642864) | 957-68-6 | CAS `957-68-6` is already deprecated on `Q4642864` (*7-ACA* flat stereoisomer group); update dewiki QID to `Q96621116` (*7beta-aminocephalosporanic acid*). | `[[7-Aminocephalosporansäure]] (957-68-6, [[:d:Q4642864|wd]]) -` |
| [[1-Phenyl-2-buten]] | [`Q27268867`](https://www.wikidata.org/wiki/Q27268867) | 1560-06-1 | CAS `1560-06-1` is already deprecated on `Q27268867` (`(E)-1-phenyl-2-butene`); update dewiki QID to `Q105297265` (or verify whether dewiki meant the `(E)` isomer). | `[[1-Phenyl-2-buten]] (1560-06-1, [[:d:Q27268867|wd]]) -` |
| [[Antiarigenin]] | [`Q82988154`](https://www.wikidata.org/wiki/Q82988154) | 749-72-4 | CAS `749-72-4` is already deprecated on `Q82988154`; **WARNING**: PubChem maps `749-72-4` to `C₂₃H₃₂O₆` (`CID 49799517`, `MCVOHUJEDFIRQZ-OMCNTIPVSA-N`), whereas both `Q82988154` and `Q76422235` have `C₂₃H₃₂O₇` — verify formula before re-pointing! | `[[Antiarigenin]] (749-72-4, [[:d:Q82988154|wd]]) -` |
| [[3-Hydroxyhexansäure]] / [[Myrmicacin]] | [`Q15425812`](https://www.wikidata.org/wiki/Q15425812) | 33044-91-6 | German label bug fixed in `qs_02_types_cleanup.qs` (`Q15425812` = 3-hydroxydecanoic acid `C₁₀H₂₀O₃`, `Q27117019` = 3-hydroxyhexanoic acid `C₆H₁₂O₃`). Confirm whether dewiki [[3-Hydroxyhexansäure]]/[[Myrmicacin]] meant `Q27117019` or `Q15425812`/`Q138337997`. | `[[3-Hydroxyhexansäure]] (14292-26-3, [[:d:Q15425812|wd]]) -` ; `[[Myrmicacin]] (33044-91-6, [[:d:Q15425812|wd]]) -` |
| [[Viscumamid]] | [`Q15427934`](https://www.wikidata.org/wiki/Q15427934) | 38184-76-8 | CAS `38184-76-8` is deprecated on `Q15427934` (`KACXIDDXMHJUSH-HUVRVWIJSA-N`); PubChem maps `38184-76-8` to `CID 165365631` (`KACXIDDXMHJUSH-WMGPRAJVSA-N`), a different stereoisomer. Verify which isomer dewiki intends. | `[[Viscumamid]] (38184-76-8, [[:d:Q15427934|wd]]) -` |
| [[Neuromedin B]] | [`Q21111685`](https://www.wikidata.org/wiki/Q21111685) | 87096-84-2 | dewiki links protein/peptide class `Q21111685` (`P31: Q8054`) with CAS `87096-84-2`; if referring to the specific decapeptide, point to `Q138201516` (or remove the CAS on the dewiki line). | `[[Neuromedin B]] (87096-84-2, [[:d:Q21111685|wd]]) -` |
| [[9,10-Dihydronaphthalin]] | [`Q27117392`](https://www.wikidata.org/wiki/Q27117392) | 17344-74-0 | dewiki links flat `Q27117392` (`4a,8a-dihydronaphthalene`, CAS `6683-61-0`) with CAS `17344-74-0` (which is on `Q138266639`, `cis-9,10-Dihydronaphthalene`). See dedicated section in `report_cas.md`. | `[[9,10-Dihydronaphthalin]] (17344-74-0, [[:d:Q27117392|wd]]) -` |
| [[Malonyl-CoA-Decarboxylase]] | [`Q6744534`](https://www.wikidata.org/wiki/Q6744534) | 9024-99-1 | Wait — `Q6744534` is right on dewiki; once `qs_03_cas_add.qs` + `qs_05a_cas_deprecate.qs` run (moving CAS `9024-99-1` from gene `Q18037165` to enzyme `Q6744534`), this warning clears automatically! | `[[Malonyl-CoA-Decarboxylase]] (9024-99-1, [[:d:Q6744534|wd]]) -` |

## Post-Merge QID Check (`qs_04_cas_merges.qs`)

After merging, Wikidata redirects handle the old QID, but updating `Fehlende Substanzen` to point directly to the surviving lower-numbered QID keeps the list clean:

- `Q129667395` → **`Q82435123`** (4-Hydroxynaphthalin-1,3-disulfonsäure: identical PubChem-verified InChIKey GMSFXHLBYYCMAT-UHFFFAOYSA-N, CID 14008496, CAS 1857-16-5)
  - ALT: `[[4-Hydroxynaphthalin-1,3-disulfonsäure]] (1857-16-5, [[:d:Q129667395|wd]]) -`
  - NEU: `[[4-Hydroxynaphthalin-1,3-disulfonsäure]] (1857-16-5, [[:d:Q82435123|wd]]) -`
- `Q110201701` → **`Q72484094`** (Ascladiol: bare stub Q72484094 (only CAS 32013-85-7) duplicate of Q110201701 (CID 160214, HLJKDERCZVTVSN-UHFFFAOYSA-N))
- `Q113504840` → **`Q83025987`** (Remifentanilsäure (GI 90291): bare stub Q113504840 (no IDs) duplicate of Q83025987 (CID 131560, CAS 132875-68-4))
  - ALT: `[[Remifentanilsäure]] (132875-68-4, [[:d:Q113504840|wd]]) -`
  - NEU: `[[Remifentanilsäure]] (132875-68-4, [[:d:Q83025987|wd]]) -`
- `Q139679242` → **`Q126600801`** (Aluminiumselenit: bare stub Q139679242 (CAS 20960-77-4 -> CID 167948) duplicate of Q126600801 (CID 167948, YPORSSIFOTVJLV-UHFFFAOYSA-H))
- `Q141637757` → **`Q125481466`** (Polonium(II)-iodid: bare stub Q125481466 (sl=3) duplicate of Q141637757 (CAS 61716-26-5, sl=0; review CID 154173812 vs 177843646 after merge))
