"""End-to-end verification suite for all QuickStatements 3.0 batches,
coverage against live Zusatzinformationen warnings, and the ChemoBot patch.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
import types
from pathlib import Path
from typing import Dict, List, Set

from fetch_warnings import (
    BASE_DIR,
    fetch_entities,
    fetch_snapshot,
    get_claim_item_ids,
    get_entity_desc,
    get_entity_label,
)
from qs_utils import parse_simple_command, validate_qs_file

OUT_DIR = BASE_DIR / "output"
CHEMOBOT_SCRIPT = Path(
    os.environ.get(
        "CHEMOBOT_SCRIPT",
        str(BASE_DIR.parent / "ChemoBot" / "createAdditionalInfoPageForMissingSubstances.py"),
    )
)

NEW_WHITELIST_QIDS = [
    "Q141501897",
    "Q141501962",
    "Q74892521",
    "Q422248",
    "Q447725",
    "Q907347",
    "Q609809",
    "Q68461428",
    "Q911922",
    "Q1936581",
    "Q1962961",
]


def _check_qs_syntax() -> tuple[bool, List[dict]]:
    print("\n[1] QS3 V1 Syntax Validation")
    qs_files = sorted(OUT_DIR.glob("*.qs"))
    if not qs_files:
        print("  FAIL: No .qs files found in output/")
        return False, []
    all_ok = True
    parsed_cmds: List[dict] = []
    for fp in qs_files:
        ok, errs, count = validate_qs_file(fp)
        status = "OK" if ok else "FAIL"
        print(f"  {fp.name}: {status} ({count} commands)")
        for e in errs:
            print(f"    ERROR: {e}")
        all_ok = all_ok and ok
        for ln in fp.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                cmd = parse_simple_command(ln)
                if cmd:
                    cmd["file"] = fp.name
                    parsed_cmds.append(cmd)
    return all_ok, parsed_cmds


def _claim_values(ent: dict, prop: str, include_deprecated: bool = True) -> List[tuple[str, str]]:
    out = []
    for c in ent.get("claims", {}).get(prop, []):
        rank = c.get("rank", "normal")
        if not include_deprecated and rank == "deprecated":
            continue
        ms = c.get("mainsnak", {})
        if ms.get("snaktype") == "value":
            v = ms.get("datavalue", {}).get("value")
            if isinstance(v, dict) and "id" in v:
                out.append((v["id"], rank))
            elif isinstance(v, str):
                out.append((v, rank))
    return out


def _check_live_wikidata(cmds: List[dict]) -> bool:
    print("\n[2] Live Wikidata Existence, Idempotency & Safety Checks")
    qids: Set[str] = set()
    for c in cmds:
        if c["op"] == "merge":
            qids.add(c["item1"])
            qids.add(c["item2"])
        else:
            qids.add(c["entity"])
            if re.match(r"^Q\d+$", str(c.get("value", ""))):
                qids.add(c["value"])
            for _, v in c.get("qualifiers", []):
                if re.match(r"^Q\d+$", str(v)):
                    qids.add(v)
            for _, v in c.get("references", []):
                if re.match(r"^Q\d+$", str(v)):
                    qids.add(v)

    entities = fetch_entities(sorted(qids))
    errors: List[str] = []

    # Check existence (no missing/redirect)
    for q in sorted(qids):
        ent = entities.get(q)
        if not ent or "missing" in ent:
            errors.append(f"MISSING entity: {q}")
        elif "redirects" in ent:
            errors.append(f"REDIRECT entity: {q} -> {ent['redirects'].get('to')}")

    # Check each command against live entity state
    merge_count = 0
    for c in cmds:
        fn = c["file"]
        op = c["op"]
        if op == "merge":
            merge_count += 1
            q1, q2 = c["item1"], c["item2"]
            if int(q1[1:]) >= int(q2[1:]):
                errors.append(f"[{fn}] MERGE order wrong: {q1} >= {q2}")
            e1, e2 = entities.get(q1, {}), entities.get(q2, {})
            if q2 in get_claim_item_ids(e1, "P6185") or q1 in get_claim_item_ids(e2, "P6185"):
                errors.append(f"[{fn}] UNSAFE MERGE: P6185 tautomer link between {q1} and {q2}")
            if q2 in get_claim_item_ids(e1, "P1889") or q1 in get_claim_item_ids(e2, "P1889"):
                errors.append(f"[{fn}] UNSAFE MERGE: P1889 different-from link between {q1} and {q2}")
            for qx, ex in ((q1, e1), (q2, e2)):
                txt = (get_entity_label(ex, "en") + " " + get_entity_label(ex, "de") + " " + get_entity_desc(ex, "en")).lower()
                if "zwitterion" in txt:
                    errors.append(f"[{fn}] UNSAFE MERGE: zwitterion term in {qx}: {txt}")
            sl1 = {k for k in e1.get("sitelinks", {}) if k.endswith("wiki") and k != "commonswiki"}
            sl2 = {k for k in e2.get("sitelinks", {}) if k.endswith("wiki") and k != "commonswiki"}
            overlap = sl1 & sl2
            if overlap:
                errors.append(f"[{fn}] UNSAFE MERGE: conflicting sitelinks {sorted(overlap)} on {q1}/{q2}")
        elif op == "add":
            ent = entities.get(c["entity"], {})
            existing = [v for v, _r in _claim_values(ent, c["property"], include_deprecated=True)]
            if c["value"] in existing:
                errors.append(f"[{fn}] NON-IDEMPOTENT ADD: {c['entity']}|{c['property']}|{c['value']} already exists")
        elif op == "remove":
            ent = entities.get(c["entity"], {})
            existing = [v for v, _r in _claim_values(ent, c["property"], include_deprecated=True)]
            if c["value"] not in existing:
                errors.append(f"[{fn}] REMOVE target missing: {c['entity']}|{c['property']}|{c['value']}")
        elif op == "deprecate":
            ent = entities.get(c["entity"], {})
            active = [v for v, r in _claim_values(ent, c["property"], include_deprecated=False)]
            if c["value"] not in active:
                errors.append(f"[{fn}] DEPRECATE target not active (normal/preferred): {c['entity']}|{c['property']}|{c['value']}")
        elif op == "add_label":
            ent = entities.get(c["entity"], {})
            cur = ent.get("labels", {}).get(c["lang"], {}).get("value")
            if cur == c["value"]:
                errors.append(f"[{fn}] NON-IDEMPOTENT LABEL: {c['entity']} L{c['lang']} already {c['value']!r}")
        elif op == "add_alias":
            ent = entities.get(c["entity"], {})
            cur = {a["value"] for a in ent.get("aliases", {}).get(c["lang"], [])}
            if c["value"] in cur:
                errors.append(f"[{fn}] NON-IDEMPOTENT ALIAS: {c['entity']} A{c['lang']} already has {c['value']!r}")

    print(f"  Checked {len(cmds)} commands ({len(qids)} unique QIDs, {merge_count} MERGE safety checks).")
    for e in errors:
        print(f"    ERROR: {e}")
    print(f"  Status: {'OK' if not errors else f'FAIL ({len(errors)} errors)'}")
    return len(errors) == 0


def _check_coverage() -> bool:
    print("\n[3] Warning Coverage Check")
    snap = fetch_snapshot(refresh=False)
    live_count = snap["warning_count"]
    parsed_count = len(snap["warnings"])
    section_m = re.search(r"\((\d+)\)", snap.get("section_line", ""))
    section_num = int(section_m.group(1)) if section_m else parsed_count

    report_types = (OUT_DIR / "report_types.md").read_text(encoding="utf-8") if (OUT_DIR / "report_types.md").exists() else ""
    report_cas = (OUT_DIR / "report_cas.md").read_text(encoding="utf-8") if (OUT_DIR / "report_cas.md").exists() else ""
    report_genes = (OUT_DIR / "dewiki_gene_to_protein.md").read_text(encoding="utf-8") if (OUT_DIR / "dewiki_gene_to_protein.md").exists() else ""
    dewiki_fixes = (OUT_DIR / "dewiki_fixes.md").read_text(encoding="utf-8") if (OUT_DIR / "dewiki_fixes.md").exists() else ""
    combined = "\n".join([report_types, report_cas, report_genes, dewiki_fixes])

    missing = []
    for w in snap["warnings"]:
        q = w["qid"]
        if q and q not in combined:
            missing.append((w["category"], q, w["article_names"]))

    print(f"  Section heading count: {section_num}, parsed warnings: {parsed_count}, live_count: {live_count}")
    print(f"  Missing QIDs across output reports: {len(missing)}")
    for m in missing[:10]:
        print(f"    MISSING: {m}")
    ok = (section_num == parsed_count == live_count) and (len(missing) == 0)
    print(f"  Status: {'OK' if ok else 'FAIL'}")
    return ok


def _check_chemobot_unit_tests(require_chemobot: bool = False) -> bool:
    print("\n[4] ChemoBot Unit Tests (stubbing pywikibot)")
    if not CHEMOBOT_SCRIPT.exists():
        if require_chemobot:
            print(f"  FAIL: {CHEMOBOT_SCRIPT} not found (--require-chemobot was specified)")
            return False
        print(
            f"  SKIP: {CHEMOBOT_SCRIPT} not found "
            "(set CHEMOBOT_SCRIPT or place a ChemoBot checkout alongside this repo to run ChemoBot unit tests)"
        )
        return True

    # Stub pywikibot and mwparserfromhell so we can import the module without installing pywikibot
    fake_pwb = types.ModuleType("pywikibot")
    fake_pwb.pagegenerators = types.ModuleType("pywikibot.pagegenerators")
    fake_data = types.ModuleType("pywikibot.data")
    fake_sparql = types.ModuleType("pywikibot.data.sparql")
    fake_sparql.SparqlQuery = object
    fake_pwb.data = fake_data
    fake_mwp = types.ModuleType("mwparserfromhell")

    orig_mods = {
        k: sys.modules.get(k)
        for k in ("pywikibot", "pywikibot.pagegenerators", "pywikibot.data", "pywikibot.data.sparql", "mwparserfromhell")
    }
    sys.modules["pywikibot"] = fake_pwb
    sys.modules["pywikibot.pagegenerators"] = fake_pwb.pagegenerators
    sys.modules["pywikibot.data"] = fake_data
    sys.modules["pywikibot.data.sparql"] = fake_sparql
    sys.modules["mwparserfromhell"] = fake_mwp

    class _FakeTarget:
        def __init__(self, qid: str, labels: dict | None = None):
            self.id = qid
            self.labels = labels if labels is not None else {}

        def isRedirectPage(self) -> bool:
            return False

        def get(self) -> None:
            return None

    class _FakeClaim:
        def __init__(self, target: _FakeTarget):
            self._t = target

        def getTarget(self) -> _FakeTarget:
            return self._t

    class _FakeItem:
        def __init__(self, qid: str, p31_targets: list[_FakeTarget], labels: dict | None = None):
            self.id = qid
            self.labels = labels or {"en": f"Item {qid}"}
            self.claims = {"P31": [_FakeClaim(t) for t in p31_targets]} if p31_targets else {}

    errors: List[str] = []
    try:
        spec = importlib.util.spec_from_file_location("chemobot_addinfo", CHEMOBOT_SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        fn = mod.get_suspicious_instance_of_item

        # 1. All 11 newly whitelisted QIDs return ""
        for wq in NEW_WHITELIST_QIDS:
            res = fn(_FakeItem("Q1", [_FakeTarget(wq, {"en": f"label-{wq}"})]))
            if res != "":
                errors.append(f"Whitelisted QID {wq} still warned: {res!r}")

        # 2. Modeling defects still warn
        for bad_q, bad_lbl in [("Q7187", "gene"), ("Q41014950", "ChEBI Ontology term")]:
            res = fn(_FakeItem("Q2", [_FakeTarget(bad_q, {"en": bad_lbl})]))
            if not res or bad_lbl not in res:
                errors.append(f"Defect QID {bad_q} did NOT warn as expected: {res!r}")

        # 3. Unlabeled target falls back to target.id (no NameError)
        res_unlabeled = fn(_FakeItem("Q3", [_FakeTarget("Q999999999", {})]))
        if "Q999999999" not in res_unlabeled:
            errors.append(f"Unlabeled fallback failed: {res_unlabeled!r}")

        # 4. Duplicate warning dedup logic in update_wikipedia_page source
        src = CHEMOBOT_SCRIPT.read_text(encoding="utf-8")
        if "dict.fromkeys(data['suspicious_instances'])" not in src:
            errors.append("Missing dict.fromkeys deduplication in update_wikipedia_page")
        if "not in results[wikidata_id][\"suspicious_instances\"]" not in src:
            errors.append("Missing append deduplication in get_infos_for_substances")

        # 5. Simulate dedup join on two identical untyped warnings
        w_text = fn(_FakeItem("Q6593447", []))
        deduped = list(dict.fromkeys([w_text, w_text]))
        joined = "".join(s if s.startswith(", ") else f", {s}" for s in deduped)
        if joined != w_text or ", ," in joined:
            errors.append(f"Dedup join failed: {joined!r}")

    except Exception as e:
        errors.append(f"Exception running ChemoBot unit test: {e!r}")
    finally:
        for k, v in orig_mods.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v

    for e in errors:
        print(f"    ERROR: {e}")
    print(f"  Status: {'OK' if not errors else f'FAIL ({len(errors)} errors)'}")
    return len(errors) == 0


def run_all_checks(use_live_wikidata: bool = True, require_chemobot: bool = False) -> bool:
    ok1, cmds = _check_qs_syntax()
    ok2 = _check_live_wikidata(cmds) if use_live_wikidata else True
    ok3 = _check_coverage()
    ok4 = _check_chemobot_unit_tests(require_chemobot=require_chemobot)
    overall = ok1 and ok2 and ok3 and ok4
    print(f"\n=== OVERALL VERIFICATION: {'PASS' if overall else 'FAIL'} ===")
    return overall


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify QuickStatements 3.0 batches, coverage, and optional ChemoBot patch.")
    parser.add_argument(
        "--require-chemobot",
        action="store_true",
        help="Fail instead of skipping if ChemoBot script is not found.",
    )
    args = parser.parse_args()
    sys.exit(0 if run_all_checks(use_live_wikidata=True, require_chemobot=args.require_chemobot) else 1)
