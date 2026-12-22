"""Workstream 2: Triage all 95 CAS / 'other' warnings (43 dup_cas, 43 cas_mismatch,
7 cas_missing, 2 other) using live Wikidata snapshot + cached PubChem PUG REST checks.

Strict chemistry safety rules:
  - Never merge zwitterion/tautomer pairs (P6185) or P1889 (different from) pairs.
  - Never trust Wikidata InChIKey alone without cross-checking P662 CIDs against PubChem.
  - Never emit speculative flat-vs-stereo CAS deprecations.

Outputs:
  - output/qs_03_cas_add.qs
  - output/qs_04_cas_merges.qs
  - output/qs_05a_cas_deprecate.qs
  - output/qs_05b_cas_zwitterion_optional.qs
  - output/qs_06_p6185_links.qs
  - output/dewiki_fixes.md
  - output/report_cas.md
"""

from __future__ import annotations

import re
import urllib.parse
from collections import Counter
from typing import Dict, List, Optional, Set, Tuple

from fetch_warnings import (
    BASE_DIR,
    DEWIKI_API,
    MISSING_PAGE,
    fetch_entities,
    fetch_pubchem_by_cas,
    fetch_pubchem_by_cids,
    fetch_snapshot,
    get_claim_item_ids,
    get_claim_strings,
    get_entity_desc,
    get_entity_label,
    http_get_json,
)
from qs_utils import qs_add, qs_deprecate, qs_merge, qs3_batch_url, write_qs_file

OUT_DIR = BASE_DIR / "output"
TODAY = "+2026-12-22T00:00:00Z/11"
PUBCHEM_QID = "Q278487"
REASON_OTHER_COMPOUND = "Q51734763"

# Explicitly vetted merge pairs (all verified against live Wikidata & PubChem)
VETTED_MERGE_PAIRS: Dict[Tuple[str, str], str] = {
    ("Q82435123", "Q129667395"): "4-Hydroxynaphthalin-1,3-disulfonsäure: identical PubChem-verified InChIKey GMSFXHLBYYCMAT-UHFFFAOYSA-N, CID 14008496, CAS 1857-16-5",
    ("Q72484094", "Q110201701"): "Ascladiol: bare stub Q72484094 (only CAS 32013-85-7) duplicate of Q110201701 (CID 160214, HLJKDERCZVTVSN-UHFFFAOYSA-N)",
    ("Q83025987", "Q113504840"): "Remifentanilsäure (GI 90291): bare stub Q113504840 (no IDs) duplicate of Q83025987 (CID 131560, CAS 132875-68-4)",
    ("Q126600801", "Q139679242"): "Aluminiumselenit: bare stub Q139679242 (CAS 20960-77-4 -> CID 167948) duplicate of Q126600801 (CID 167948, YPORSSIFOTVJLV-UHFFFAOYSA-H)",
    ("Q125481466", "Q141637757"): "Polonium(II)-iodid: bare stub Q125481466 (sl=3) duplicate of Q141637757 (CAS 61716-26-5, sl=0; review CID 154173812 vs 177843646 after merge)",
}

# Explicitly vetted missing-CAS additions (item_qid, cas, references, summary)
VETTED_CAS_ADDS: List[dict] = [
    {
        "qid": "Q27465336",
        "cas": "187148-13-6",
        "refs": [("S248", PUBCHEM_QID), ("S662", '"5388925"'), ("S813", TODAY)],
        "summary": "add CAS 187148-13-6 verified via PubChem CID 5388925 (Sanglifehrin A)",
    },
    {
        "qid": "Q6744534",
        "cas": "9024-99-1",
        "refs": [("S854", '"https://iubmb.qmul.ac.uk/enzyme/EC4/1/1/9.html"'), ("S813", TODAY)],
        "summary": "add enzyme CAS 9024-99-1 for EC 4.1.1.9 (malonyl-CoA decarboxylase) from IUBMB",
    },
    {
        "qid": "Q120736151",
        "cas": "66693-95-6",
        "refs": [("S248", PUBCHEM_QID), ("S662", '"177841645"'), ("S813", TODAY)],
        "summary": "add CAS 66693-95-6 verified via PubChem CID 177841645 (einsteinium(II) chloride)",
    },
    {
        "qid": "Q124465844",
        "cas": "70292-44-3",
        "refs": [("S248", PUBCHEM_QID), ("S662", '"175097868"'), ("S813", TODAY)],
        "summary": "add CAS 70292-44-3 verified via PubChem CID 175097868 (einsteinium(II) iodide)",
    },
    {
        "qid": "Q124397524",
        "cas": "70292-43-2",
        "refs": [("S248", PUBCHEM_QID), ("S662", '"177841734"'), ("S813", TODAY)],
        "summary": "add CAS 70292-43-2 verified via PubChem CID 177841734 (einsteinium(II) bromide)",
    },
]

# High-confidence wrong-entity CAS deprecations (NOT speculative flat-vs-stereo guesses)
VETTED_CAS_DEPRECATIONS: List[dict] = [
    {
        "qid": "Q18037165",
        "cas": "9024-99-1",
        "correct_qid": "Q6744534",
        "summary": "deprecate EC 4.1.1.9 enzyme CAS 9024-99-1 on human MLYCD gene item",
        "rationale": "`Q18037165` is the *Homo sapiens* gene `MLYCD` (`Q7187`); `9024-99-1` is the IUBMB CAS number for enzyme EC `4.1.1.9` (`Q6744534`).",
    },
    {
        "qid": "Q105133605",
        "cas": "60976-49-0",
        "correct_qid": "Q5549854",
        "summary": "deprecate CAS 60976-49-0 on flat CID 115063; PubChem assigns it to geraniin Q5549854 (CID 3001497)",
        "rationale": "PubChem assigns `60976-49-0` exclusively to `CID 3001497` (`JQQBXPCJFAKSPG-SVYIMCMUSA-N` = `Q5549854`), not `CID 115063` (`Q105133605`).",
    },
    {
        "qid": "Q27107745",
        "cas": "1331909-01-3",
        "correct_qid": "Q82426251",
        "summary": "deprecate deuterated-compound CAS 1331909-01-3 on unlabeled N(2)-phenylacetylglutamine",
        "rationale": "PubChem confirms `1331909-01-3` is `d5`-deuterated `N²-[(²H₅)Phenylacetyl]-L-glutamine` (`JFLIEFSWGNOPJJ-CJMNRESHSA-N` = `Q82426251`).",
    },
    {
        "qid": "Q107834093",
        "cas": "51234-22-1",
        "correct_qid": "Q82947718",
        "summary": "deprecate butanenitrile CAS 51234-22-1 on propanenitrile item Q107834093",
        "rationale": "PubChem confirms `51234-22-1` is `2-(4-Hydroxy-3-nitrophenyl)butanenitrile` (`GGVUDMNCNFJLTF-UHFFFAOYSA-N` = `Q82947718`), different connectivity from propanenitrile `Q107834093`.",
    },
]

# Known dewiki fix recommendations (with clear reason)
DEWIKI_FIX_REASONS: Dict[str, str] = {
    "Q2996215": "German Wikipedia article [[Convallatoxin]] already exists; remove from `Fehlende Substanzen` or verify redirect.",
    "Q18211759": "CAS `12063-10-4` belongs to `Fe₂MnO₄` (`Q83019753`), NOT manganese(II) oxalate (`Q18211759`, correct CAS `640-67-5`).",
    "Q107834093": "CAS `51234-22-1` belongs to `2-(4-hydroxy-3-nitrophenyl)butanenitrile` (`Q82947718`); dewiki title says `propionitril` — check whether the article actually meant `propanenitrile` (different CAS) or `butanenitrile`.",
    "Q4642864": "CAS `957-68-6` is already deprecated on `Q4642864` (*7-ACA* flat stereoisomer group); update dewiki QID to `Q96621116` (*7beta-aminocephalosporanic acid*).",
    "Q27268867": "CAS `1560-06-1` is already deprecated on `Q27268867` (`(E)-1-phenyl-2-butene`); update dewiki QID to `Q105297265` (or verify whether dewiki meant the `(E)` isomer).",
    "Q82988154": "CAS `749-72-4` is already deprecated on `Q82988154`; **WARNING**: PubChem maps `749-72-4` to `C₂₃H₃₂O₆` (`CID 49799517`, `MCVOHUJEDFIRQZ-OMCNTIPVSA-N`), whereas both `Q82988154` and `Q76422235` have `C₂₃H₃₂O₇` — verify formula before re-pointing!",
    "Q15425812": "German label bug fixed in `qs_02_types_cleanup.qs` (`Q15425812` = 3-hydroxydecanoic acid `C₁₀H₂₀O₃`, `Q27117019` = 3-hydroxyhexanoic acid `C₆H₁₂O₃`). Confirm whether dewiki [[3-Hydroxyhexansäure]]/[[Myrmicacin]] meant `Q27117019` or `Q15425812`/`Q138337997`.",
    "Q15427934": "CAS `38184-76-8` is deprecated on `Q15427934` (`KACXIDDXMHJUSH-HUVRVWIJSA-N`); PubChem maps `38184-76-8` to `CID 165365631` (`KACXIDDXMHJUSH-WMGPRAJVSA-N`), a different stereoisomer. Verify which isomer dewiki intends.",
    "Q21111685": "dewiki links protein/peptide class `Q21111685` (`P31: Q8054`) with CAS `87096-84-2`; if referring to the specific decapeptide, point to `Q138201516` (or remove the CAS on the dewiki line).",
    "Q27117392": "dewiki links flat `Q27117392` (`4a,8a-dihydronaphthalene`, CAS `6683-61-0`) with CAS `17344-74-0` (which is on `Q138266639`, `cis-9,10-Dihydronaphthalene`). See dedicated section in `report_cas.md`.",
    "Q6744534": "Wait — `Q6744534` is right on dewiki; once `qs_03_cas_add.qs` + `qs_05a_cas_deprecate.qs` run (moving CAS `9024-99-1` from gene `Q18037165` to enzyme `Q6744534`), this warning clears automatically!",
}


def _fetch_missing_lines() -> Dict[str, List[str]]:
    url = (
        f"{DEWIKI_API}?action=query&titles={urllib.parse.quote(MISSING_PAGE)}"
        f"&prop=revisions&rvprop=content&rvslots=main&format=json"
    )
    pages = http_get_json(url, timeout=40)["query"]["pages"]
    text = ""
    for p in pages.values():
        revs = p.get("revisions", [])
        if revs:
            text = revs[0].get("slots", {}).get("main", {}).get("*", "")
    by_qid: Dict[str, List[str]] = {}
    for ln in text.splitlines():
        for qid in re.findall(r"\[\[:d:(Q\d+)", ln):
            by_qid.setdefault(qid, []).append(ln)
    return by_qid


def _is_zwitterion_item(ent: dict) -> bool:
    txt = (get_entity_label(ent, "en") + " " + get_entity_label(ent, "de") + " " + get_entity_desc(ent, "en")).lower()
    return "zwitterion" in txt


def _merge_safety_check(q1: str, q2: str, ents: Dict[str, dict]) -> Tuple[bool, str]:
    e1, e2 = ents.get(q1, {}), ents.get(q2, {})
    if not e1 or not e2 or "missing" in e1 or "missing" in e2:
        return False, "missing entity"
    if q2 in get_claim_item_ids(e1, "P6185") or q1 in get_claim_item_ids(e2, "P6185"):
        return False, "linked by P6185 (tautomer of)"
    if q2 in get_claim_item_ids(e1, "P1889") or q1 in get_claim_item_ids(e2, "P1889"):
        return False, "linked by P1889 (different from)"
    for qx, ex in ((q1, e1), (q2, e2)):
        txt = (get_entity_label(ex, "en") + " " + get_entity_label(ex, "de") + " " + get_entity_desc(ex, "en")).lower()
        for kw in ("zwitterion", "anion", "cation", "hydrate", "isotope"):
            if kw in txt:
                return False, f"safety keyword '{kw}' in {qx}"
    sl1 = {k for k in e1.get("sitelinks", {}) if k.endswith("wiki") and k != "commonswiki"}
    sl2 = {k for k in e2.get("sitelinks", {}) if k.endswith("wiki") and k != "commonswiki"}
    overlap = sl1 & sl2
    if overlap:
        return False, f"conflicting sitelinks {sorted(overlap)}"
    return True, "ok"


def _cid_ik_discrepancies(ent: dict, pc_cids: Dict[str, Optional[dict]]) -> List[str]:
    wd_iks = set(get_claim_strings(ent, "P235"))
    issues = []
    for cid in get_claim_strings(ent, "P662"):
        row = pc_cids.get(cid)
        if row and row.get("InChIKey") and wd_iks and row["InChIKey"] not in wd_iks:
            issues.append(f"CID `{cid}` has PubChem IK `{row['InChIKey']}` != WD IK `{sorted(wd_iks)[0]}`")
    return issues


def run(refresh: bool = False) -> dict:
    snap = fetch_snapshot(refresh=refresh)
    ents = dict(snap["entities"])
    cas_warnings = [w for w in snap["warnings"] if w["category"] in ("dup_cas", "cas_mismatch", "cas_missing", "other")]

    # Ensure extra referenced QIDs exist in ents
    extra_qids = ["Q27117393", "Q138337997", "Q27117019", "Q6744534", "Q18037165", "Q5549854", "Q105133605"]
    missing_qids = [q for q in extra_qids if q not in ents]
    if missing_qids:
        ents.update(fetch_entities(missing_qids))

    # Gather PubChem data (uses local cache)
    all_cids: Set[str] = set()
    all_cas: Set[str] = set()
    for w in cas_warnings:
        if w["cas"]:
            all_cas.add(w["cas"])
        for q in [w["qid"]] + w["other_qids"]:
            if q in ents:
                all_cids.update(get_claim_strings(ents[q], "P662"))
    for q in ("Q27117393", "Q138337997", "Q27117019"):
        if q in ents:
            all_cids.update(get_claim_strings(ents[q], "P662"))
            all_cas.update(get_claim_strings(ents[q], "P231"))

    pc_cids = fetch_pubchem_by_cids(sorted(all_cids))
    pc_cas = fetch_pubchem_by_cas(sorted(all_cas))

    # 1. qs_03_cas_add.qs
    cas_add_cmds: List[str] = []
    for spec in VETTED_CAS_ADDS:
        q, cas = spec["qid"], spec["cas"]
        existing_cas = get_claim_strings(ents.get(q, {}), "P231", include_deprecated=True)
        if cas not in existing_cas:
            cas_add_cmds.append(qs_add(q, "P231", f'"{cas}"', references=spec["refs"], summary=spec["summary"]))

    # 2. qs_04_cas_merges.qs
    merge_cmds: List[str] = []
    merge_pair_set: Set[Tuple[str, str]] = set()
    for (qa, qb), reason in VETTED_MERGE_PAIRS.items():
        q_low, q_high = (qa, qb) if int(qa[1:]) < int(qb[1:]) else (qb, qa)
        ok, why = _merge_safety_check(q_low, q_high, ents)
        if ok:
            merge_cmds.append(qs_merge(q_low, q_high, summary=reason[:180]))
            merge_pair_set.add((q_low, q_high))
        else:
            print(f"  SKIPPED UNSAFE MERGE {q_low}/{q_high}: {why}")

    # 3. qs_05a_cas_deprecate.qs
    dep_cmds: List[str] = []
    dep_qids_cas: Set[Tuple[str, str]] = set()
    for spec in VETTED_CAS_DEPRECATIONS:
        q, cas, cq = spec["qid"], spec["cas"], spec["correct_qid"]
        active_cas = get_claim_strings(ents.get(q, {}), "P231", include_deprecated=False)
        if cas in active_cas:
            dep_cmds.append(
                qs_deprecate(
                    q,
                    "P231",
                    f'"{cas}"',
                    qualifiers=[("P2241", REASON_OTHER_COMPOUND), ("P8327", cq)],
                    summary=spec["summary"],
                )
            )
            dep_qids_cas.add((q, cas))

    # 4. Zwitterion pairs: qs_06_p6185_links.qs + qs_05b_cas_zwitterion_optional.qs
    zw_pairs: List[Tuple[str, str, str, str]] = []  # (name, q_neutral, q_zw, cas)
    p6185_cmds: List[str] = []
    zw_opt_cmds: List[str] = []
    seen_zw_pairs: Set[Tuple[str, str]] = set()
    for w in cas_warnings:
        group_qs = [q for q in ([w["qid"]] + w["other_qids"]) if q and q in ents]
        zw_qs = [q for q in group_qs if _is_zwitterion_item(ents[q])]
        if not zw_qs:
            continue
        neut_candidates = [q for q in group_qs if not _is_zwitterion_item(ents[q])]
        if not neut_candidates:
            continue
        cas = w["cas"]
        for q_zw in zw_qs:
            # Prefer the neutral item already linked via P6185; next prefer one with active CAS
            linked = [q for q in neut_candidates if q in get_claim_item_ids(ents[q_zw], "P6185") or q_zw in get_claim_item_ids(ents[q], "P6185")]
            active_neut = [q for q in neut_candidates if cas and cas in get_claim_strings(ents[q], "P231", include_deprecated=False)]
            q_neut = (linked[0] if linked else (active_neut[0] if active_neut else neut_candidates[0]))
            if (q_neut, q_zw) in seen_zw_pairs:
                continue
            seen_zw_pairs.add((q_neut, q_zw))
            name = " / ".join(w["article_names"])
            zw_pairs.append((name, q_neut, q_zw, cas or ""))
            # Check reciprocal P6185 links
            if q_zw not in get_claim_item_ids(ents.get(q_neut, {}), "P6185"):
                p6185_cmds.append(qs_add(q_neut, "P6185", q_zw, summary=f"add reciprocal tautomer link (P6185) to zwitterion {q_zw}"))
            if q_neut not in get_claim_item_ids(ents.get(q_zw, {}), "P6185"):
                p6185_cmds.append(qs_add(q_zw, "P6185", q_neut, summary=f"add reciprocal tautomer link (P6185) to neutral form {q_neut}"))
            # Optional CAS deprecation on zwitterion
            if cas and cas in get_claim_strings(ents.get(q_zw, {}), "P231", include_deprecated=False):
                zw_opt_cmds.append(
                    qs_deprecate(
                        q_zw,
                        "P231",
                        f'"{cas}"',
                        qualifiers=[("P2241", REASON_OTHER_COMPOUND), ("P8327", q_neut)],
                        summary=f"OPTIONAL: deprecate neutral CAS {cas} on zwitterion item (refer to {q_neut})",
                    )
                )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    n03, ok03, e03 = write_qs_file(OUT_DIR / "qs_03_cas_add.qs", cas_add_cmds)
    n04, ok04, e04 = write_qs_file(OUT_DIR / "qs_04_cas_merges.qs", merge_cmds)
    n05a, ok05a, e05a = write_qs_file(OUT_DIR / "qs_05a_cas_deprecate.qs", dep_cmds)
    n05b, ok05b, e05b = write_qs_file(OUT_DIR / "qs_05b_cas_zwitterion_optional.qs", zw_opt_cmds)
    n06, ok06, e06 = write_qs_file(OUT_DIR / "qs_06_p6185_links.qs", p6185_cmds)

    # Classify every one of the 95 warnings for report_cas.md
    classified_rows = []
    counts = Counter()
    internal_cid_ik_bugs = []
    for w in cas_warnings:
        q1 = w["qid"]
        cas = w["cas"]
        e1 = ents.get(q1, {})
        pair_keys = {tuple(sorted((q1, oq), key=lambda x: int(x[1:]))) for oq in w["other_qids"]} if q1 else set()

        # Check internal CID vs InChIKey discrepancies
        for qx in [q1] + w["other_qids"]:
            if qx in ents:
                for disc in _cid_ik_discrepancies(ents[qx], pc_cids):
                    msg_disc = f"`{qx}` ({get_entity_label(ents[qx], 'en')}): {disc}"
                    if msg_disc not in internal_cid_ik_bugs:
                        internal_cid_ik_bugs.append(msg_disc)

        is_zw = any(_is_zwitterion_item(ents.get(qx, {})) for qx in [q1] + w["other_qids"])
        if w["category"] == "cas_missing":
            if any(spec["qid"] == q1 and spec["cas"] == cas for spec in VETTED_CAS_ADDS):
                bucket = "missing_cas_verified"
            else:
                bucket = "needs_manual_review"
        elif pair_keys & merge_pair_set:
            bucket = "exact_duplicate_merge"
        elif any((qx, cas) in dep_qids_cas for qx in [q1] + w["other_qids"]):
            bucket = "cas_wrong_on_wikidata"
        elif is_zw:
            # 7-ACA already has CAS deprecated on Q4642864 (dewiki points to Q4642864)
            if q1 == "Q4642864":
                bucket = "dewiki_fix_only"
            else:
                bucket = "zwitterion_tautomer_pair"
        elif q1 in ("Q2996215", "Q18211759", "Q27268867", "Q82988154", "Q15427934"):
            bucket = "dewiki_fix_only"
        else:
            bucket = "needs_manual_review"

        counts[bucket] += 1
        classified_rows.append((bucket, w))

    # Build dewiki_fixes.md using live wikitext from Fehlende Substanzen
    print(f"Fetching exact live lines from de:{MISSING_PAGE} for dewiki_fixes.md ...")
    live_lines_by_qid = _fetch_missing_lines()
    dw_md: List[str] = [
        "# dewiki Fixes (`Wikipedia:Redaktion Chemie/Fehlende Substanzen`)",
        "",
        f"Generated from `{snap['source_page']}` (`{snap['section_line']}`, snapshot `{snap['fetched_at']}`).",
        "",
        "## Items Requiring dewiki Updates (or Review After Wikidata QS3 Batches)",
        "",
        "| dewiki Article(s) | Current QID | CAS | Action / Reason | Live Wikitext Line |",
        "|---|---|---|---|---|",
    ]
    for qid, reason in DEWIKI_FIX_REASONS.items():
        w_match = next((w for w in cas_warnings if w["qid"] == qid), None)
        arts = " / ".join(f"[[{a}]]" for a in w_match["article_names"]) if w_match else f"`{qid}`"
        cas = w_match["cas"] if (w_match and w_match["cas"]) else "—"
        lines_live = live_lines_by_qid.get(qid, [])
        live_str = " ; ".join(f"`{ln}`" for ln in lines_live) if lines_live else "*(not matched)*"
        dw_md.append(f"| {arts} | [`{qid}`](https://www.wikidata.org/wiki/{qid}) | {cas} | {reason} | {live_str} |")

    dw_md.extend([
        "",
        "## Post-Merge QID Check (`qs_04_cas_merges.qs`)",
        "",
        "After merging, Wikidata redirects handle the old QID, but updating `Fehlende Substanzen` to point directly to the surviving lower-numbered QID keeps the list clean:",
        "",
    ])
    for (q_low, q_high), reason in VETTED_MERGE_PAIRS.items():
        live_high = live_lines_by_qid.get(q_high, [])
        dw_md.append(f"- `{q_high}` → **`{q_low}`** ({reason})")
        for ln in live_high:
            dw_md.append(f"  - ALT: `{ln}`")
            dw_md.append(f"  - NEU: `{ln.replace(f'[[:d:{q_high}|', f'[[:d:{q_low}|')}`")
    dw_md.append("")
    (OUT_DIR / "dewiki_fixes.md").write_text("\n".join(dw_md), encoding="utf-8")

    # Build report_cas.md
    rc: List[str] = [
        "# Workstream 2 Report: CAS Conflicts, Duplicates & Missing CAS (95 Warnings)",
        "",
        f"Generated from `{snap['source_page']}` (`{snap['section_line']}`, snapshot `{snap['fetched_at']}`).",
        "",
        "## Summary",
        "",
        "| Classification | Count | Batch / Output |",
        "|---|---:|---|",
        f"| `missing_cas_verified` | {counts['missing_cas_verified']} | [`qs_03_cas_add.qs`](qs_03_cas_add.qs) ({n03} cmds, `{'OK' if ok03 else 'FAIL'}`) |",
        f"| `exact_duplicate_merge` | {counts['exact_duplicate_merge']} | [`qs_04_cas_merges.qs`](qs_04_cas_merges.qs) ({n04} cmds, `{'OK' if ok04 else 'FAIL'}`) |",
        f"| `cas_wrong_on_wikidata` | {counts['cas_wrong_on_wikidata']} | [`qs_05a_cas_deprecate.qs`](qs_05a_cas_deprecate.qs) ({n05a} cmds, `{'OK' if ok05a else 'FAIL'}`) |",
        f"| `zwitterion_tautomer_pair` *(do NOT merge!)* | {counts['zwitterion_tautomer_pair']} | [`qs_06_p6185_links.qs`](qs_06_p6185_links.qs) ({n06} cmds) & optional [`qs_05b_cas_zwitterion_optional.qs`](qs_05b_cas_zwitterion_optional.qs) ({n05b} cmds) |",
        f"| `dewiki_fix_only` | {counts['dewiki_fix_only']} | [`dewiki_fixes.md`](dewiki_fixes.md) |",
        f"| `needs_manual_review` | {counts['needs_manual_review']} | Listed below with PubChem + Wikidata evidence |",
        f"| **Total** | **{len(cas_warnings)}** | 43 `dup_cas` + 43 `cas_mismatch` + 7 `cas_missing` + 2 `other` |",
        "",
        "### QuickStatements 3.0 Direct Links",
        "",
    ]
    for fname, cmds, count in [
        ("qs_03_cas_add.qs", cas_add_cmds, n03),
        ("qs_04_cas_merges.qs", merge_cmds, n04),
        ("qs_05a_cas_deprecate.qs", dep_cmds, n05a),
        ("qs_05b_cas_zwitterion_optional.qs", zw_opt_cmds, n05b),
        ("qs_06_p6185_links.qs", p6185_cmds, n06),
    ]:
        if count:
            rc.append(f"- [`{fname}`]({fname}) ({count} cmds): [Open in QS 3.0]({qs3_batch_url(cmds)})")
        else:
            rc.append(f"- [`{fname}`]({fname}) (0 cmds — all already in place on live Wikidata)")
    rc.append("")

    # Dedicated answers to Calle Cool's three other talk-page sections
    rc.extend([
        "## Answers to Open Sections on `User_talk:AdrianoRutz`",
        "",
        "### 1. Geraniin — `Q105133605` vs `Q5549854` (CAS `60976-49-0`)",
        "- Calle Cool asked on 27 March 2026 whether `60976-49-0` belongs on `Q105133605` or `Q5549854` (suspecting `Q105133605`).",
        "- **PubChem verification says the opposite**: `60976-49-0` resolves exclusively to PubChem `CID 3001497` (`JQQBXPCJFAKSPG-SVYIMCMUSA-N`, *Geraniin*) = **`Q5549854`**. `Q105133605` (`CID 115063`, flat `JQQBXPCJFAKSPG-UHFFFAOYSA-N`) does NOT list `60976-49-0` in its PubChem synonyms.",
        "- **Action**: Keep `60976-49-0` on `Q5549854`; deprecate it on `Q105133605` with `P2241: Q51734763`, `P8327: Q5549854` (included in `qs_05a_cas_deprecate.qs`).",
        "",
        "### 2. cis-9,10-Dihydronaphthalin — `Q27117392` / `Q27117393` vs `Q138266639` (CAS `17344-74-0`)",
        "- The three items differ in stereochemistry layer of their InChIKeys:",
        "  - `Q27117392` (*4a,8a-dihydronaphthalene*, flat): `VWKKDGVKAXUQEB-UHFFFAOYSA-N`, `CAS 6683-61-0`, `CID 15555390`",
        "  - `Q27117393` (*cis-4a,8a-dihydronaphthalene*): `VWKKDGVKAXUQEB-AOOOYVTPSA-N` (`SA-N` = **absolute** stereochemistry, no CID)",
        "  - `Q138266639` (*cis-9,10-Dihydronaphthalene*, from SciFinder): `VWKKDGVKAXUQEB-AOOOYVTPNA-N` (`NA-N` = **relative** cis stereochemistry, `CAS 17344-74-0`), **and** it links flat `CID 15555390` (`UHFFFAOYSA-N`).",
        "- **Action**: Do NOT merge `Q27117393` and `Q138266639` blindly; they encode absolute (`SA-N`) vs relative (`NA-N`) stereo descriptors (a meso compound — verify `4a,8a` cis symmetry!). Also check whether `dewiki` should point to `Q138266639` or `Q27117392` and note that `Q138266639` shouldn't carry flat `CID 15555390`.",
        "",
        "### 3. Neuromedin B — `Q21111685` vs `Q138201516` (CAS `87096-84-2`)",
        "- `Q21111685` is typed as protein/peptide class (`P31: Q8054`, 7 sitelinks), while `Q138201516` is the specific defined chemical entity (`P31: Q113145171`, `YPFNACALNKVZNK-MFNIMNRCSA-N`, `CID 6324606`, `CAS 87096-84-2`).",
        "- **Action**: Not duplicates — keep separate (consistent with WikiProject Chemistry / AdrianoRutz's note on species-specific proteins). On `dewiki`, either point `Fehlende Substanzen` to `Q138201516` if specifically documenting the decapeptide with CAS `87096-84-2`, or remove the CAS from the `Q21111685` line.",
        "",
    ])

    # Internal Wikidata CID vs InChIKey discrepancies caught by PubChem check!
    rc.extend([
        "## Internal Wikidata `P662` CID ↔ `P235` InChIKey Discrepancies Caught",
        "",
        "These items looked like duplicates or matches on Wikidata until cross-checked against PubChem PUG REST:",
        "",
    ])
    for d in internal_cid_ik_bugs:
        rc.append(f"- {d}")
    if not internal_cid_ik_bugs:
        rc.append("- *(none)*")
    rc.append("")

    # Critical safety callouts
    rc.extend([
        "## Notable Items Intentionally Excluded from Auto-Merge / Auto-Edit",
        "",
        "- **Dichlorpentoxid (`Q3617460` vs `Q138659058`)**: Do NOT merge. English Wikipedia explicitly distinguishes two `Cl₂O₅` isomers: `264271-80-9` (*trioxo[μ-(peroxy-κO:κO')]dichlorine*) vs `224299-16-5` (*perchloryl chloride peroxide*, PubChem `CID 153991604`).",
        "- **Fumigaclavin C (`Q15410968` vs `Q73400119`)**: Identical `P235` on Wikidata ONLY because `Q15410968` links `CID 173878`, whose true PubChem InChIKey is `OSICWVVWEXKSBD-HXLPLIFYSA-N` (3 defined stereocenters), whereas `Q73400119` links `CID 57339223` (`OSICWVVWEXKSBD-LFAYTRTRSA-N`, 4 defined stereocenters). Needs manual stereochemistry reconciliation.",
        "- **Antiarigenin (`Q82988154` vs `Q76422235`, CAS `749-72-4`)**: PubChem maps `749-72-4` to `CID 49799517` (`C₂₃H₃₂O₆`, `MCVOHUJEDFIRQZ-OMCNTIPVSA-N`), whereas BOTH Wikidata items have molecular formula **`C₂₃H₃₂O₇`** (`FMCCZSFBYFYVDN-...`)! Flagged for chemistry verification.",
        "- **Einsteinium(III)-bromid (`Q108919658`, CAS `72461-17-7`)**: PubChem returns **`CID 180573`** (*Einsteinium-253 tribromide*, isotope-specific), so excluded from `qs_03_cas_add.qs`.",
        "- **Technetium(IV)-bromid (`Q105064362`, CAS `74078-05-0`)**: PubChem has no CAS synonym for `CID 154410213` and 0 hits for `74078-05-0`, so excluded from `qs_03_cas_add.qs`.",
        "- **3-Hydroxyhexansäure / Myrmicacin (`Q15425812`, CAS `33044-91-6`)**: `33044-91-6` is already on separate item `Q138337997` (*Myrmicacin*); PubChem groups `14292-26-3` and `33044-91-6` under `CID 26612`, so do not auto-merge until `(R)`-enantiomer vs racemate is verified. The wrong German label on `Q15425812` is fixed in `qs_02_types_cleanup.qs`.",
        "- **Viscumamid (`Q15427934`, CAS `38184-76-8`)**: Already deprecated on Wikidata. PubChem confirms `38184-76-8` is `CID 165365631` (`KACXIDDXMHJUSH-WMGPRAJVSA-N`), a different stereoisomer from `Q15427934` (`CID 91699031`, `KACXIDDXMHJUSH-HUVRVWIJSA-N`).",
        "- **Zwitterion pairs (9 pairs)**: Never merged — WikiProject Chemistry models neutral and zwitterion forms separately with reciprocal `P6185` (*tautomer of*). Note: `Q106314654` (*L-allothreonine zwitterion*) also carries `144-98-9` in addition to `28954-12-3`.",
        "",
    ])

    # Detailed table of Zwitterion pairs
    rc.extend([
        "## Zwitterion / Tautomer Pairs (Do NOT Merge)",
        "",
        "| dewiki Article(s) | Neutral Item | Zwitterion Item | CAS | Reciprocal `P6185` Present? |",
        "|---|---|---|---|---|",
    ])
    for name, q_neut, q_zw, cas in zw_pairs:
        has_fw = q_zw in get_claim_item_ids(ents.get(q_neut, {}), "P6185")
        has_bw = q_neut in get_claim_item_ids(ents.get(q_zw, {}), "P6185")
        status = "Yes (both)" if (has_fw and has_bw) else f"Partial ({has_fw}/{has_bw})"
        rc.append(f"| {name} | [`{q_neut}`](https://www.wikidata.org/wiki/{q_neut}) | [`{q_zw}`](https://www.wikidata.org/wiki/{q_zw}) | `{cas}` | {status} |")
    rc.append("")

    # Complete inventory table of ALL 95 warnings
    rc.extend([
        "## Complete Inventory of All 95 CAS & Other Warnings",
        "",
        "| # | Category | Bucket | dewiki Article(s) | Main QID | Other QID(s) | CAS | PubChem (`CAS`→CID / IK) |",
        "|---:|---|---|---|---|---|---|---|",
    ])
    for idx, (bucket, w) in enumerate(classified_rows, start=1):
        arts = " / ".join(f"[[{a}]]" for a in w["article_names"])
        q1 = w["qid"]
        oq_str = ", ".join(f"[`{o}`](https://www.wikidata.org/wiki/{o})" for o in w["other_qids"]) or "—"
        cas = w["cas"] or "—"
        pc_rows = [r for r in pc_cas.get(w["cas"] or "", []) if "CID" in r]
        pc_str = f"CID `{pc_rows[0]['CID']}` (`{pc_rows[0]['InChIKey']}`)" if pc_rows else "*(none)*"
        rc.append(f"| {idx} | `{w['category']}` | `{bucket}` | {arts} | [`{q1}`](https://www.wikidata.org/wiki/{q1}) | {oq_str} | `{cas}` | {pc_str} |")
    rc.append("")

    (OUT_DIR / "report_cas.md").write_text("\n".join(rc), encoding="utf-8")

    print(
        f"triage_cas: qs_03={n03} ({'OK' if ok03 else 'FAIL'}), "
        f"qs_04={n04} ({'OK' if ok04 else 'FAIL'}), "
        f"qs_05a={n05a} ({'OK' if ok05a else 'FAIL'}), "
        f"qs_05b={n05b} ({'OK' if ok05b else 'FAIL'}), "
        f"qs_06={n06} ({'OK' if ok06 else 'FAIL'}) | "
        f"total={len(cas_warnings)} | internal_cid_ik_bugs={len(internal_cid_ik_bugs)}"
    )
    return {
        "total": len(cas_warnings),
        "buckets": dict(counts),
        "qs_03": n03,
        "qs_04": n04,
        "qs_05a": n05a,
        "qs_05b": n05b,
        "qs_06": n06,
        "errors": e03 + e04 + e05a + e05b + e06,
    }


if __name__ == "__main__":
    run(refresh=False)
