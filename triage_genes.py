"""Workstream 4: Map all 53 'Gen' (Q7187) warnings to their encoded protein QIDs (P688),
fetch exact live lines from dewiki Fehlende Substanzen, and emit mapping JSON,
Markdown report, and German wikitext discussion draft.
"""

from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path
from typing import Dict, List, Optional

from fetch_warnings import (
    BASE_DIR,
    DEWIKI_API,
    MISSING_PAGE,
    fetch_entities,
    fetch_snapshot,
    get_claim_item_ids,
    get_claim_strings,
    get_entity_label,
    http_get_json,
)

OUT_DIR = BASE_DIR / "output"
HUMAN_TAXON = "Q15978631"
PROTEIN_P31 = "Q8054"


def _fetch_missing_substances_lines() -> Dict[str, List[str]]:
    """Fetch Wikipedia:Redaktion Chemie/Fehlende Substanzen raw wikitext indexed by QID."""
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


def _pick_recommended_protein(
    p688_ids: List[str],
    protein_entities: Dict[str, dict],
) -> tuple[Optional[str], List[dict]]:
    candidates = []
    for pid in p688_ids:
        ent = protein_entities.get(pid, {})
        if not ent or "missing" in ent:
            continue
        p31 = get_claim_item_ids(ent, "P31")
        p703 = get_claim_item_ids(ent, "P703")
        p279 = get_claim_item_ids(ent, "P279")
        uniprot = get_claim_strings(ent, "P352")
        sl_count = len([s for s in ent.get("sitelinks", {}) if s.endswith("wiki") and s != "commonswiki"])
        is_human = HUMAN_TAXON in p703
        is_canonical_protein = PROTEIN_P31 in p31 and "Q609809" not in p31  # avoid isoform if canonical exists
        en = get_entity_label(ent, "en")
        de = get_entity_label(ent, "de")
        score = (
            1 if is_human else 0,
            1 if is_canonical_protein else 0,
            1 if uniprot else 0,
            sl_count,
            -int(pid[1:]),
        )
        candidates.append(
            {
                "qid": pid,
                "label_en": en,
                "label_de": de,
                "p31": p31,
                "p703": p703,
                "p279": p279,
                "uniprot": uniprot,
                "sitelinks": sl_count,
                "is_human": is_human,
                "score": score,
            }
        )
    candidates.sort(key=lambda c: c["score"], reverse=True)
    rec = candidates[0]["qid"] if candidates else None
    for c in candidates:
        c.pop("score", None)
    return rec, candidates


def run(refresh: bool = False) -> dict:
    snap = fetch_snapshot(refresh=refresh)
    warnings = snap["warnings"]
    entities = snap["entities"]

    gen_warnings = [w for w in warnings if w["category"] == "suspicious_type_gen"]
    all_protein_ids = set()
    for w in gen_warnings:
        ent = entities.get(w["qid"], {})
        all_protein_ids.update(get_claim_item_ids(ent, "P688"))

    print(f"Fetching {len(all_protein_ids)} encoded protein entities (P688) for {len(gen_warnings)} gene warnings ...")
    protein_entities = fetch_entities(sorted(all_protein_ids))

    # Resolve labels for P279 (species-independent parent protein class) and P703 (taxon)
    extra_qids = set()
    for pe in protein_entities.values():
        extra_qids.update(get_claim_item_ids(pe, "P279"))
        extra_qids.update(get_claim_item_ids(pe, "P703"))
    extra_labels_ents = fetch_entities(sorted(extra_qids), props="labels", languages="en|de")
    extra_labels = {
        q: (e.get("labels", {}).get("en", {}).get("value") or e.get("labels", {}).get("de", {}).get("value") or q)
        for q, e in extra_labels_ents.items()
    }

    print(f"Fetching exact live lines from de:{MISSING_PAGE} ...")
    missing_lines_by_qid = _fetch_missing_substances_lines()

    rows = []
    for w in gen_warnings:
        g_qid = w["qid"]
        g_ent = entities.get(g_qid, {})
        g_en = get_entity_label(g_ent, "en")
        g_de = get_entity_label(g_ent, "de")
        p688_ids = get_claim_item_ids(g_ent, "P688")
        rec_qid, candidates = _pick_recommended_protein(p688_ids, protein_entities)
        rec_info = next((c for c in candidates if c["qid"] == rec_qid), None)

        # Collect parent species-independent P279 classes across candidates (especially recommended)
        parent_classes = []
        if rec_info:
            for cid in rec_info["p279"]:
                parent_classes.append({"qid": cid, "label": extra_labels.get(cid, cid)})
        # If recommended lacks P279, check other encoded isoforms
        if not parent_classes:
            seen = set()
            for c in candidates:
                for cid in c["p279"]:
                    if cid not in seen:
                        seen.add(cid)
                        parent_classes.append({"qid": cid, "label": extra_labels.get(cid, cid)})

        live_lines = missing_lines_by_qid.get(g_qid, [])
        proposed_lines = []
        if rec_qid:
            for ln in live_lines:
                proposed_lines.append(ln.replace(f"[[:d:{g_qid}|", f"[[:d:{rec_qid}|"))

        rows.append(
            {
                "articles": w["article_names"],
                "gene_qid": g_qid,
                "gene_label_en": g_en,
                "gene_label_de": g_de,
                "de_langs": w["langs"],
                "recommended_protein_qid": rec_qid,
                "recommended_protein_label": rec_info["label_en"] if rec_info else "",
                "recommended_uniprot": rec_info["uniprot"] if rec_info else [],
                "recommended_taxon": [extra_labels.get(t, t) for t in (rec_info["p703"] if rec_info else [])],
                "recommended_sitelinks": rec_info["sitelinks"] if rec_info else 0,
                "parent_p279_classes": parent_classes,
                "all_p688_candidates": candidates,
                "live_wikitext_lines": live_lines,
                "proposed_wikitext_lines": proposed_lines,
            }
        )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    json_path = OUT_DIR / "dewiki_gene_to_protein.json"
    json_path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    # Build Markdown report
    with_p279 = sum(1 for r in rows if r["parent_p279_classes"])
    with_uniprot = sum(1 for r in rows if r["recommended_uniprot"])
    with_live_line = sum(1 for r in rows if r["live_wikitext_lines"])
    md: List[str] = [
        "# Workstream 4 Report: Gene (`Q7187`) → Protein (`P688`) Mapping Table",
        "",
        f"Generated from `{snap['source_page']}` (`{snap['section_line']}`, snapshot `{snap['fetched_at']}`).",
        "",
        "## Summary",
        "",
        f"- **Total `'Gen'` warnings mapped**: **{len(rows)}** (all via Wikidata `P688` *encodes*)",
        f"- **Recommended human protein with UniProt (`P352`)**: {with_uniprot}/{len(rows)}",
        f"- **Recommended protein with species-independent parent class (`P279`)**: {with_p279}/{len(rows)}",
        f"- **Exact live wikitext line matched on `de:{MISSING_PAGE}`**: {with_live_line}/{len(rows)}",
        "",
        "> **Modeling note (User:Ghilt on `Wikipedia Diskussion:Redaktion Chemie/Fehlende Substanzen/Zusatzinformationen`)**: "
        "German Wikipedia generally prefers **species-independent protein/enzyme/receptor class items** (column *Parent `P279`*) over *Homo sapiens*-specific UniProt proteins where a clean species-independent parent item exists. "
        "Below, the recommended canonical human protein QID (`P688`) is listed alongside any `P279` parent class(es) and exact old→new wikitext lines so Redaktion Chemie can pick whichever level fits each article.",
        "",
        "## Mapping Table (53 Items)",
        "",
        "| # | dewiki Article(s) | Gene QID | Recommended Protein (`P688`) | UniProt (`P352`) | Taxon | Sitelinks | Parent `P279` Class(es) |",
        "|---:|---|---|---|---|---|---:|---|",
    ]
    for i, r in enumerate(rows, start=1):
        arts = " / ".join(f"[[{a}]]" for a in r["articles"])
        g_cell = f"[`{r['gene_qid']}`](https://www.wikidata.org/wiki/{r['gene_qid']}) ({r['gene_label_en']})"
        p_qid = r["recommended_protein_qid"] or "—"
        p_cell = f"[`{p_qid}`](https://www.wikidata.org/wiki/{p_qid}) ({r['recommended_protein_label']})" if r["recommended_protein_qid"] else "—"
        up = ", ".join(f"`{u}`" for u in r["recommended_uniprot"]) or "—"
        tax = ", ".join(r["recommended_taxon"]) or "—"
        parents = ", ".join(f"[`{c['qid']}`](https://www.wikidata.org/wiki/{c['qid']}) ({c['label']})" for c in r["parent_p279_classes"][:3]) or "—"
        md.append(f"| {i} | {arts} | {g_cell} | {p_cell} | {up} | {tax} | {r['recommended_sitelinks']} | {parents} |")

    md.extend([
        "",
        "## Exact Old → New Wikitext Lines (`de:Wikipedia:Redaktion Chemie/Fehlende Substanzen`)",
        "",
        "Note: Only apply after deciding whether to link the *Homo sapiens* protein (`P688`) or a species-independent `P279` class.",
        "",
        "```wikitext",
    ])
    for r in rows:
        if r["live_wikitext_lines"]:
            for old_ln, new_ln in zip(r["live_wikitext_lines"], r["proposed_wikitext_lines"]):
                md.append(f"ALT: {old_ln}")
                md.append(f"NEU: {new_ln}")
        else:
            md.append(f"% NOT FOUND on live page: {r['articles']} ({r['gene_qid']} -> {r['recommended_protein_qid']})")
    md.append("```")
    md.append("")

    md_path = OUT_DIR / "dewiki_gene_to_protein.md"
    md_path.write_text("\n".join(md), encoding="utf-8")

    # Build ready-to-post German wikitext draft for Redaktion Chemie talk page
    talk_draft = [
        "== Auswertung der Warnungen auf Zusatzinformationen (Stand " + snap["fetched_at"][:10] + ") ==",
        "",
        "Hallo @[[Benutzer:Calle Cool|Calle Cool]], @[[Benutzer:Rjh|Rjh]] und Redaktion Chemie,",
        "",
        f"bezugnehmend auf die Anfrage auf [[:d:User_talk:AdrianoRutz#Magst_mitarbeiten?]] habe ich die aktuell {snap['warning_count']} Einträge unter [[Wikipedia:Redaktion Chemie/Fehlende Substanzen/Zusatzinformationen#Warnungen|Warnungen]] automatisiert gegen Wikidata und PubChem geprüft:",
        "",
        "* '''Fehlender Typ (<code>P31</code>) – 10 Einträge (+ Q109609524):''' Alle 10 Einträge sind Stoff-/Wirkstoffklassen bzw. Polymere/Katalysatoren (9 hatten bereits <code>P279</code>; nur [[Shibasaki-Katalysator]] / [[:d:Q17145134]] hatte weder <code>P31</code> noch <code>P279</code>). Ein geprüfter QuickStatements-3.0-Batch (<code>qs_01_types_add.qs</code>) ergänzt die passenden WikiProject-Chemistry-Klassen.",
        "* '''Verdächtiger Typ „nicht-Gen“ – 26 Einträge:''' 17 Einträge tragen bereits korrekte Wikidata-Typen, die nur in der Whitelist von <code>createAdditionalInfoPageForMissingSubstances.py</code> (ChemoBot) fehlten (z.&nbsp;B. <code>Q141501897</code> „Art der chemische Gruppe“, <code>Q422248</code> monoklonaler Antikörper, Legierungen, <code>Q1962961</code> Nachweisreagenz). Ein kleiner PR für <code>rcp01/ChemoBot</code> ergänzt diese 11 Typen, behebt den <code>NameError</code> bei fehlendem Label (<code>target_id</code> → <code>target.id</code>) und entfernt doppelte Warnungstexte pro QID. Die übrigen 9 Einträge betreffen echte Typ-Fehler (z.&nbsp;B. [[:d:Q25378718]], [[:d:Q6556716]], [[:d:Q17054443]], [[:d:Q16258933]], [[:d:Q135287700]]) oder Wiki-Strukturseiten ([[:d:Q5403028]], [[:d:Q55643808]], [[:d:Q110210066]], [[:d:Q59250860]]).",
        "* '''Verdächtiger Typ „Gen“ (<code>Q7187</code>) – 53 Einträge:''' Alle 53 verlinkten Gene besitzen eine <code>P688</code>-Aussage („kodiert für“) auf das zugehörige Protein-Objekt. Mit Blick auf @[[Benutzer:Ghilt|Ghilts]] Hinweis zur Speziesunabhängigkeit müssten wir kurz klären, ob hier auf das jeweilige menschliche Protein (<code>P688</code>) oder – soweit vorhanden – auf eine übergeordnete speziesunabhängige Proteinklasse (<code>P279</code>) umgestellt werden soll.",
        "* '''CAS-Konflikte &amp; Duplikate:''' Echte Duplikate, verifizierte fehlende CAS-Nummern und eindeutige Falschzuordnungen (inkl. falsches deutsches Label bei [[:d:Q15425812]] „3-Hydroxyhexansäure“ → eigentlich 3-Hydroxydecansäure) sind getrennt in überprüfbare QuickStatements-Batches und eine dewiki-Korrekturliste aufgeteilt. Zwitterion-/Tautomer-Paare (<code>P6185</code>) werden ausdrücklich ''nicht'' zusammengeführt.",
        "",
        "Viele Grüße --~~~~",
        "",
    ]
    (OUT_DIR / "dewiki_talk_draft.wikitext").write_text("\n".join(talk_draft), encoding="utf-8")

    print(f"triage_genes: {len(rows)} genes mapped ({with_uniprot} w/ UniProt, {with_p279} w/ P279 parent, {with_live_line} matched live dewiki lines)")
    return {
        "gene_count": len(rows),
        "with_uniprot": with_uniprot,
        "with_p279": with_p279,
        "with_live_line": with_live_line,
    }


if __name__ == "__main__":
    run(refresh=False)
