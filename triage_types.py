"""Workstream 1: Triage untyped (P31 missing) and non-gene suspicious-type items,
plus Q109609524 (untyped duplicate-CAS item) and the Q15425812 German label bug.

Outputs:
  - output/qs_01_types_add.qs
  - output/qs_02_types_cleanup.qs
  - output/report_types.md
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Set, Tuple

from fetch_warnings import (
    BASE_DIR,
    fetch_entities,
    fetch_snapshot,
    get_claim_item_ids,
    get_claim_strings,
    get_entity_desc,
    get_entity_label,
)
from qs_utils import qs_add, qs_alias, qs_label, qs_remove, qs3_batch_url, write_qs_file

OUT_DIR = BASE_DIR / "output"

# The 11 canonical WikiProject Chemistry QIDs proposed for ChemoBot's whitelist
CHEMOBOT_PROPOSED_WHITELIST: Dict[str, str] = {
    "Q141501897": "type of chemical group",
    "Q141501962": "class of chemical groups",
    "Q74892521": "imprecise class of chemical entities",
    "Q422248": "monoclonal antibody",
    "Q447725": "aluminium alloy",
    "Q907347": "ferroalloy",
    "Q609809": "protein isoform",
    "Q68461428": "transmembrane transport protein superfamily",
    "Q911922": "colourant",
    "Q1936581": "mineral group",
    "Q1962961": "analytical reagent (Nachweisreagenz)",
}

# Verified additive P31 / P279 fixes (every QID verified against live Wikidata API)
# Each entry: qid -> {"add": [(prop, val, summary)], "remove": [(prop, val, summary)], "note": str}
CURATED_TYPE_FIXES: Dict[str, dict] = {
    # --- 10 untyped items from Warnungen ---
    "Q6593447": {
        "add": [("P31", "Q47154513", "add structural class of chemical entities (P31) for Purine analogue")],
        "remove": [],
        "note": "Has P279: Q50429865 (antimetabolite). 11 interwiki links; structural chemical class.",
    },
    "Q1445686": {
        "add": [("P31", "Q47154513", "add structural class of chemical entities (P31) for ketolides")],
        "remove": [],
        "note": "Has P279: Q422687 (macrolides) and MeSH P486. Structural chemical class.",
    },
    "Q1812439": {
        "add": [("P31", "Q119896085", "add type of polymer (P31) for vinyl polymer")],
        "remove": [],
        "note": "Has P279: Q99600509 (organic polymer). Matches Q80294 (cellulose) typing.",
    },
    "Q17145134": {
        "add": [
            ("P31", "Q56256173", "add functional chemical class (P31) for Shibasaki catalysts"),
            ("P279", "Q238156", "add subclass of coordination complex (P279)"),
            ("P279", "Q12385831", "add subclass of catalyst (P279)"),
        ],
        "remove": [],
        "note": "Only untyped item also lacking P279. Hetero-bimetallic coordination complex asymmetric catalysts [Ln(binol)3(M)3].",
    },
    "Q50430332": {
        "add": [("P31", "Q56256173", "add functional chemical class (P31) for complement inactivating agents")],
        "remove": [],
        "note": "Has P279: Q249619 (immunosuppressive drug) and MeSH P486. Functional class.",
    },
    "Q4774757": {
        "add": [("P31", "Q2585617", "add drug class (P31) for antigonadotropin")],
        "remove": [],
        "note": "Has P279: Q12140 (medication). Pharmacological drug class.",
    },
    "Q139674632": {
        "add": [("P31", "Q47154513", "add structural class of chemical entities (P31) for Orphine")],
        "remove": [],
        "note": "Has P279: Q427523 (opioid). Class of synthetic opioids.",
    },
    "Q42807558": {
        "add": [("P31", "Q119896085", "add type of polymer (P31) for powdered cellulose")],
        "remove": [],
        "note": "Has P279: Q80294 (cellulose) and E460ii (P628). Matches Q80294 (cellulose) which uses P31: Q119896085.",
    },
    "Q76388875": {
        "add": [("P31", "Q47154513", "add structural class of chemical entities (P31) for dimethylamines")],
        "remove": [],
        "note": "Has P279: Q17189838 (methylamine) and MeSH P486. Structural class of derivatives.",
    },
    "Q50430428": {
        "add": [("P31", "Q56256173", "add functional chemical class (P31) for P2X receptor antagonists")],
        "remove": [],
        "note": "Has P279: Q50430427 (purinergic P2 receptor antagonists) and MeSH P486. Functional class.",
    },
    # --- Bonus untyped item discovered inside CAS duplicate warnings ---
    "Q109609524": {
        "add": [("P31", "Q113145171", "add type of chemical entity (P31) for Antimony(III) oxide hydroxide nitrate")],
        "remove": [],
        "note": "Found inside duplicate-CAS warning for Antimon(III)-nitrat (20328-96-5). Has P279: Q11173 but no P31.",
    },
    # --- Genuinely mistyped items from non-gene suspicious-type warnings ---
    "Q25378718": {
        "add": [("P31", "Q2585617", "add drug class (P31) replacing ChEBI Ontology term")],
        "remove": [("P31", "Q41014950", "remove meta-class ChEBI Ontology term (P31)")],
        "note": "NS3/4A inhibitors — class of HCV drugs, currently mistyped as Q41014950 (ChEBI Ontology term).",
    },
    "Q135287700": {
        "add": [("P31", "Q59199015", "add group of stereoisomers (P31) for Ketamir-2 (1 undefined stereocenter)")],
        "remove": [],
        "note": "Ketamir-2 (enwiki, PubChem CID 172323799: DefinedAtomStereoCount=0, UndefinedAtomStereoCount=1). Keeps valid P31: Q5421154 (experimental drug).",
    },
    "Q6556716": {
        "add": [
            ("P31", "Q56256173", "add functional chemical class (P31) for Lipokine"),
            ("P279", "Q11364", "move hormone from P31 to P279 (subclass of hormone)"),
        ],
        "remove": [("P31", "Q11364", "remove hormone from P31; Lipokine is a class of hormones")],
        "note": "Lipokines are a class of lipid hormones, not a single hormone instance.",
    },
    "Q17054443": {
        "add": [("P31", "Q56256173", "add functional chemical class (P31) for Glycosyl donor")],
        "remove": [("P31", "Q14860489", "remove molecular function (P31); chemical role class")],
        "note": "Glycosyl donors are a functional class of chemical entities, not a GO molecular function.",
    },
    "Q16258933": {
        "add": [("P31", "Q56256173", "add functional chemical class (P31) for Glycosyl acceptor")],
        "remove": [("P31", "Q14860489", "remove molecular function (P31); chemical role class")],
        "note": "Glycosyl acceptors are a functional class of chemical entities, not a GO molecular function.",
    },
}

DEWIKI_SPECIAL_NOTES: Dict[str, str] = {
    "Q5403028": "Permanent Wikimedia duplicate item (`Q21286738`). Check proper chemical class `Q6951350` (*N-acylethanolamine*) and consider updating the dewiki `Fehlende Substanzen` link.",
    "Q55643808": "Wikimedia set index article (`Q15623926`) for dichloronitrobenzene isomers. Keep on dewiki Stoffgruppen/Begriffsklärung or link individual isomers instead of expecting a chemical P31.",
    "Q110210066": "Wikimedia disambiguation page (`Q4167410`) for chlorobenzonitrile isomers. Needs a proper chemical-group item (or isomer split) rather than changing P31.",
    "Q59250860": "Obsoleted InterPro protein family (`Q81408532`) carrying CAS `133425-01-1`. Needs manual domain verification whether Andropin should be typed as protein/peptide (`Q8054`/`Q17339814`) or redirected/replaced on dewiki.",
}

# Verified German label bug discovered via CAS 33044-91-6 warning
LABEL_FIX_QIDS = ["Q15425812", "Q27117019", "Q138337997", "Q6951350"]


def _has_item_claim(entity: dict, prop: str, target_qid: str) -> bool:
    return target_qid in get_claim_item_ids(entity, prop)


def _format_type_list(entity: dict, prop: str, target_labels: dict) -> str:
    ids = get_claim_item_ids(entity, prop)
    if not ids:
        return "—"
    out = []
    for tid in ids:
        lbl = target_labels.get(tid, {}).get("en") or target_labels.get(tid, {}).get("de") or tid
        out.append(f"`{tid}` ({lbl})")
    return ", ".join(out)


def run(refresh: bool = False) -> dict:
    snap = fetch_snapshot(refresh=refresh)
    warnings = snap["warnings"]
    entities = dict(snap["entities"])
    target_labels = dict(snap["target_labels"])

    # Ensure extra QIDs (Q27117019, Q138337997, Q6951350, Q109609524, Q15425812) are loaded
    extra_needed = [q for q in LABEL_FIX_QIDS + ["Q109609524"] if q not in entities]
    if extra_needed:
        entities.update(fetch_entities(extra_needed))

    no_type_warnings = [w for w in warnings if w["category"] == "no_type"]
    susp_other_warnings = [w for w in warnings if w["category"] == "suspicious_type_other"]

    add_cmds: List[str] = []
    cleanup_cmds: List[str] = []
    skipped_already_present: List[str] = []

    # Build QS3 additive & cleanup commands idempotently against live snapshot
    for qid, spec in CURATED_TYPE_FIXES.items():
        ent = entities.get(qid)
        if not ent or "missing" in ent:
            continue
        for prop, val, summary in spec["add"]:
            if not _has_item_claim(ent, prop, val):
                add_cmds.append(qs_add(qid, prop, val, summary=summary))
            else:
                skipped_already_present.append(f"{qid}|{prop}|{val}")
        for prop, val, summary in spec["remove"]:
            if _has_item_claim(ent, prop, val):
                cleanup_cmds.append(qs_remove(qid, prop, val, summary=summary))
            else:
                skipped_already_present.append(f"-{qid}|{prop}|{val}")

    # Label bug fix: Q15425812 (3-hydroxydecanoic acid) has wrong de label "3-Hydroxyhexansäure"
    q_dec = entities.get("Q15425812", {})
    if q_dec and q_dec.get("labels", {}).get("de", {}).get("value") != "3-Hydroxydecansäure":
        cleanup_cmds.append(
            qs_label("Q15425812", "de", "3-Hydroxydecansäure", summary="fix wrong de label (C10H20O3 is decanoic, not hexanoic)")
        )
    existing_dec_aliases = {a["value"] for a in q_dec.get("aliases", {}).get("de", [])}
    if q_dec and "Myrmicacin" not in existing_dec_aliases:
        cleanup_cmds.append(
            qs_alias("Q15425812", "de", "Myrmicacin", summary="add common German synonym alias")
        )

    q_hex = entities.get("Q27117019", {})
    if q_hex and q_hex.get("labels", {}).get("de", {}).get("value") != "3-Hydroxyhexansäure":
        cleanup_cmds.append(
            qs_label("Q27117019", "de", "3-Hydroxyhexansäure", summary="add de label for 3-hydroxyhexanoic acid (C6H12O3)")
        )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    n_add, ok_add, err_add = write_qs_file(OUT_DIR / "qs_01_types_add.qs", add_cmds)
    n_cln, ok_cln, err_cln = write_qs_file(OUT_DIR / "qs_02_types_cleanup.qs", cleanup_cmds)

    # Classify the 26 non-gene suspicious-type items
    wl_gaps = []
    wd_defects = []
    dewiki_special = []
    for w in susp_other_warnings:
        qid = w["qid"]
        ent = entities.get(qid, {})
        p31_ids = get_claim_item_ids(ent, "P31")
        if any(pid in CHEMOBOT_PROPOSED_WHITELIST for pid in p31_ids):
            wl_gaps.append((w, ent, p31_ids))
        elif qid in CURATED_TYPE_FIXES:
            wd_defects.append((w, ent, p31_ids))
        else:
            dewiki_special.append((w, ent, p31_ids))

    # Build report_types.md
    lines: List[str] = [
        "# Workstream 1 Report: Untyped & Non-Gene Suspicious-Type Warnings",
        "",
        f"Generated from `{snap['source_page']}` (`{snap['section_line']}`, snapshot `{snap['fetched_at']}`).",
        "",
        "## Summary",
        "",
        f"- **Untyped items (`no_type`)**: {len(no_type_warnings)} (plus bonus untyped item `Q109609524` from duplicate-CAS warnings)",
        f"- **Non-gene suspicious-type items (`suspicious_type_other`)**: {len(susp_other_warnings)}",
        f"  - ChemoBot whitelist gaps (valid Wikidata types, fixed in PR): **{len(wl_gaps)}**",
        f"  - Genuine Wikidata typing defects (fixed via QS3): **{len(wd_defects)}**",
        f"  - dewiki mapping / special items (manual decision): **{len(dewiki_special)}**",
        f"- **Pure additive batch**: [`qs_01_types_add.qs`](qs_01_types_add.qs) — **{n_add} commands** (validator: `{'OK' if ok_add else 'FAIL'}`)",
        f"- **Cleanup & label-fix batch**: [`qs_02_types_cleanup.qs`](qs_02_types_cleanup.qs) — **{n_cln} commands** (validator: `{'OK' if ok_cln else 'FAIL'}`)",
        "",
    ]
    if skipped_already_present:
        lines.append(f"> Note: {len(skipped_already_present)} command(s) skipped because already present on live Wikidata: {', '.join(skipped_already_present)}")
        lines.append("")

    if n_add:
        lines.append(f"- [Open `qs_01_types_add.qs` directly in QuickStatements 3.0]({qs3_batch_url(add_cmds)})")
    if n_cln:
        lines.append(f"- [Open `qs_02_types_cleanup.qs` directly in QuickStatements 3.0]({qs3_batch_url(cleanup_cmds)})")
    lines.append("")

    # Table 1: Untyped items
    lines.extend([
        "## 1. Untyped Items (`P31` Missing) + Bonus `Q109609524`",
        "",
        "| dewiki Article(s) | QID | Label (en / de) | Current `P279` | Proposed `P31` / `P279` | Rationale |",
        "|---|---|---|---|---|---|",
    ])
    for w in no_type_warnings:
        q = w["qid"]
        ent = entities.get(q, {})
        spec = CURATED_TYPE_FIXES.get(q, {"add": [], "note": ""})
        en = get_entity_label(ent, "en")
        de = get_entity_label(ent, "de")
        arts = " / ".join(f"[[{a}]]" for a in w["article_names"])
        adds = ", ".join(f"`{p}`→`{v}`" for p, v, _ in spec["add"])
        lines.append(f"| {arts} | [`{q}`](https://www.wikidata.org/wiki/{q}) | {en} / {de} | {_format_type_list(ent, 'P279', target_labels)} | {adds} | {spec['note']} |")

    q_bonus = "Q109609524"
    eb = entities.get(q_bonus, {})
    sb = CURATED_TYPE_FIXES[q_bonus]
    lines.append(
        f"| *(from [[Antimon(III)-nitrat]] dup CAS)* | [`{q_bonus}`](https://www.wikidata.org/wiki/{q_bonus}) | "
        f"{get_entity_label(eb, 'en')} / {get_entity_label(eb, 'de')} | {_format_type_list(eb, 'P279', target_labels)} | "
        f"`P31`→`Q113145171` | {sb['note']} |"
    )
    lines.append("")

    # Table 2a: ChemoBot whitelist gaps
    lines.extend([
        "## 2a. Non-Gene Suspicious Types — ChemoBot Whitelist Gaps (No Wikidata Edit Needed)",
        "",
        "These items carry valid WikiProject Chemistry `P31` values that were missing from `ChemoBot`'s hardcoded whitelist and are addressed by the `rcp01/ChemoBot` PR.",
        "",
        "| dewiki Article | QID | Current `P31` | Proposed Whitelist Label |",
        "|---|---|---|---|",
    ])
    for w, ent, p31_ids in wl_gaps:
        q = w["qid"]
        arts = " / ".join(f"[[{a}]]" for a in w["article_names"])
        matched = ", ".join(f"`{pid}` ({CHEMOBOT_PROPOSED_WHITELIST[pid]})" for pid in p31_ids if pid in CHEMOBOT_PROPOSED_WHITELIST)
        lines.append(f"| {arts} | [`{q}`](https://www.wikidata.org/wiki/{q}) | {_format_type_list(ent, 'P31', target_labels)} | {matched} |")
    lines.append("")

    # Table 2b: Wikidata defects
    lines.extend([
        "## 2b. Non-Gene Suspicious Types — Wikidata Typing Defects (Fixed in QS3)",
        "",
        "| dewiki Article | QID | Current `P31` | Additions (`qs_01`) | Removals (`qs_02`) | Rationale |",
        "|---|---|---|---|---|---|",
    ])
    for w, ent, _p31_ids in wd_defects:
        q = w["qid"]
        spec = CURATED_TYPE_FIXES[q]
        arts = " / ".join(f"[[{a}]]" for a in w["article_names"])
        adds = ", ".join(f"`{p}`→`{v}`" for p, v, _ in spec["add"])
        rems = ", ".join(f"-`{p}`→`{v}`" for p, v, _ in spec["remove"]) or "—"
        lines.append(f"| {arts} | [`{q}`](https://www.wikidata.org/wiki/{q}) | {_format_type_list(ent, 'P31', target_labels)} | {adds} | {rems} | {spec['note']} |")
    lines.append("")

    # Table 2c: dewiki / special items
    lines.extend([
        "## 2c. Non-Gene Suspicious Types — dewiki Mapping / Special Items (Manual Review)",
        "",
        "| dewiki Article | QID | Current `P31` | Notes / Recommendation |",
        "|---|---|---|---|",
    ])
    for w, ent, _p31_ids in dewiki_special:
        q = w["qid"]
        arts = " / ".join(f"[[{a}]]" for a in w["article_names"])
        note = DEWIKI_SPECIAL_NOTES.get(q, f"Manual review required (`{w['msg']}`).")
        lines.append(f"| {arts} | [`{q}`](https://www.wikidata.org/wiki/{q}) | {_format_type_list(ent, 'P31', target_labels)} | {note} |")
    q_nae = entities.get("Q6951350", {})
    if q_nae:
        lines.extend([
            "",
            f"> Verified alternative for `Q5403028` (*Ethanolamide*): [`Q6951350`](https://www.wikidata.org/wiki/Q6951350) "
            f"(`{get_entity_label(q_nae, 'en')}` / `{get_entity_label(q_nae, 'de')}`, P31: `{', '.join(get_claim_item_ids(q_nae, 'P31'))}`, "
            f"{len(q_nae.get('sitelinks', {}))} sitelinks).",
        ])
    lines.append("")

    # Section 3: Label bug
    q_myrm = entities.get("Q138337997", {})
    lines.extend([
        "## 3. German Label Bug Found (`3-Hydroxyhexansäure` / `Myrmicacin`)",
        "",
        "- [`Q15425812`](https://www.wikidata.org/wiki/Q15425812) is **3-hydroxydecanoic acid** (`C₁₀H₂₀O₃`, PubChem CID `26612`, CAS `14292-26-3`, InChIKey `FYSSBMZUBSBFJL-UHFFFAOYSA-N`, enwiki: *Myrmicacin*), "
        f"but currently has the **wrong German label** `{q_dec.get('labels', {}).get('de', {}).get('value', '')}`! Fixed in `qs_02_types_cleanup.qs` → `3-Hydroxydecansäure` + alias `Myrmicacin`.",
        "- [`Q27117019`](https://www.wikidata.org/wiki/Q27117019) is the actual **3-hydroxyhexanoic acid** (`C₆H₁₂O₃`, PubChem CID `151492`, CAS `10191-24-9`, InChIKey `HPMGFDVTYHWBAG-UHFFFAOYSA-N`), "
        f"with German label currently `{q_hex.get('labels', {}).get('de', {}).get('value', '(missing)')}`. Added in `qs_02_types_cleanup.qs` → `3-Hydroxyhexansäure`.",
        f"- **Duplicate/stereoisomer note on CAS `33044-91-6`**: [`Q138337997`](https://www.wikidata.org/wiki/Q138337997) (*Myrmicacin*, P31: `{', '.join(get_claim_item_ids(q_myrm, 'P31'))}`, CAS: `{', '.join(get_claim_strings(q_myrm, 'P231'))}`, CID: `{', '.join(get_claim_strings(q_myrm, 'P662'))}`) "
        "carries CAS `33044-91-6` with the same flat InChIKey `FYSSBMZUBSBFJL-UHFFFAOYSA-N`. PubChem lists both `14292-26-3` and `33044-91-6` as synonyms of CID `26612`, so **do not auto-merge** until a chemist confirms whether `33044-91-6` represents the `(R)`-enantiomer (natural myrmicacin) vs. the unspecified racemate.",
        "",
    ])

    report_path = OUT_DIR / "report_types.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")

    summary = {
        "no_type_count": len(no_type_warnings),
        "suspicious_other_count": len(susp_other_warnings),
        "whitelist_gaps": len(wl_gaps),
        "wd_defects": len(wd_defects),
        "dewiki_special": len(dewiki_special),
        "qs_01_commands": n_add,
        "qs_01_ok": ok_add,
        "qs_02_commands": n_cln,
        "qs_02_ok": ok_cln,
        "errors": err_add + err_cln,
    }
    print(f"triage_types: qs_01={n_add} cmds ({'OK' if ok_add else 'FAIL'}), qs_02={n_cln} cmds ({'OK' if ok_cln else 'FAIL'}), wl_gaps={len(wl_gaps)}, wd_defects={len(wd_defects)}, dewiki_special={len(dewiki_special)}")
    return summary


if __name__ == "__main__":
    run(refresh=False)
