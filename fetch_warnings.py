"""Fetch live warnings from dewiki Redaktion Chemie Zusatzinformationen,
batch-fetch Wikidata entities, and provide cached PubChem PUG REST helpers.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Sequence

UA = "RedaktionChemieTriage/1.0 (https://www.wikidata.org/wiki/User_talk:AdrianoRutz)"
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SNAPSHOT_PATH = DATA_DIR / "snapshot.json"
PUBCHEM_CACHE_PATH = DATA_DIR / "pubchem_cache.json"

DEWIKI_API = "https://de.wikipedia.org/w/api.php"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
PUBCHEM_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
WARN_PAGE = "Wikipedia:Redaktion Chemie/Fehlende Substanzen/Zusatzinformationen"
MISSING_PAGE = "Wikipedia:Redaktion Chemie/Fehlende Substanzen"


def http_get_json(url: str, retries: int = 3, backoff: float = 1.5, timeout: int = 25) -> dict:
    """HTTP GET JSON with descriptive Wikimedia User-Agent and retry backoff."""
    last_err: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            last_err = e
            if attempt < retries:
                wait = backoff * (2 ** (attempt - 1))
                if e.code in (429, 503):
                    wait = max(wait, 3.0 * attempt)
                time.sleep(wait)
        except Exception as e:
            last_err = e
            if attempt < retries:
                time.sleep(backoff * (2 ** (attempt - 1)))
    raise RuntimeError(f"GET failed after {retries} attempts for {url}: {last_err}")


def classify_warning(msg: str) -> str:
    if "ist kein Typ im Wikidata Element angegeben" in msg:
        return "no_type"
    if 'hat einen verdächtigen Typ: "Gen"' in msg:
        return "suspicious_type_gen"
    if "hat einen verdächtigen Typ:" in msg:
        return "suspicious_type_other"
    if "CAS-Wikidata-Zuordnungsfehler" in msg:
        return "cas_mismatch"
    if "WD-Fehler (CAS Nummer in keinem Wikidata Element" in msg:
        return "cas_missing"
    if "WD-Fehler (zusätzlich weitere Wikidata Elemente" in msg:
        return "dup_cas"
    return "other"


def parse_warning_line(line: str) -> dict:
    # Primary QID and interwiki language count
    qm = re.search(r"\[\[:d:(Q\d+)\|(-?\d+)\]\]", line)
    qid = qm.group(1) if qm else None
    langs = int(qm.group(2)) if qm else -1

    # Extract article titles between "vorhanden für " and ", CAS:"
    nm = re.search(r"vorhanden für\s+(.+?),\s*CAS:", line)
    name_chunk = nm.group(1) if nm else ""
    article_names = re.findall(r"\[\[([^|\]]+)(?:\|[^\]]+)?\]\]", name_chunk)
    # Remove redirect target duplicates like "(Weiterleitung auf [[...]])"
    if "Weiterleitung auf" in name_chunk:
        filtered = []
        for part in name_chunk.split("/"):
            m_first = re.search(r"\[\[([^|\]]+)", part)
            if m_first:
                filtered.append(m_first.group(1))
        if filtered:
            article_names = filtered

    # Extract CAS and message after CAS:
    cm = re.search(r"CAS:(?:\{\{CASRN\|([^}]+)\}\}|(-)),\s*(.+)$", line)
    if cm:
        cas = cm.group(1) or None
        if cas == "-":
            cas = None
        msg = cm.group(3).strip()
    else:
        cas_fallback = re.search(r"\{\{CASRN\|([^}]+)\}\}", line)
        cas = cas_fallback.group(1) if cas_fallback else None
        msg = line.strip()

    other_qids = []
    for oq in re.findall(r"\bQ\d+\b", msg):
        if oq != qid and oq not in other_qids:
            other_qids.append(oq)

    # Also detect German article existence warning
    de_existing_match = re.search(r"dabei auch anderer Artikel \[\[([^|\]]+)", line)
    de_existing = de_existing_match.group(1) if de_existing_match else None

    return {
        "article_names": article_names,
        "qid": qid,
        "langs": langs,
        "cas": cas,
        "msg": msg,
        "other_qids": other_qids,
        "de_existing": de_existing,
        "category": classify_warning(msg),
        "raw": line,
    }


def fetch_warn_section() -> tuple[str, list[dict]]:
    sec_url = (
        f"{DEWIKI_API}?action=parse&page={urllib.parse.quote(WARN_PAGE)}"
        f"&prop=sections&format=json"
    )
    sections = http_get_json(sec_url)["parse"]["sections"]
    warn_sec = None
    for s in sections:
        if s.get("line", "").startswith("Warnungen"):
            warn_sec = s
            break
    if not warn_sec:
        raise RuntimeError(f"Could not find 'Warnungen' section on {WARN_PAGE}")

    wt_url = (
        f"{DEWIKI_API}?action=parse&page={urllib.parse.quote(WARN_PAGE)}"
        f"&section={warn_sec['index']}&prop=wikitext&format=json"
    )
    wikitext = http_get_json(wt_url)["parse"]["wikitext"]["*"]
    lines = [ln for ln in wikitext.splitlines() if ln.startswith("*")]
    warnings = [parse_warning_line(ln) for ln in lines]
    return warn_sec["line"], warnings


def fetch_entities(qids: Sequence[str], props: str = "labels|descriptions|aliases|claims|sitelinks", languages: str = "en|de") -> Dict[str, dict]:
    """Batch fetch Wikidata entities (50 per request)."""
    unique = sorted({q for q in qids if q and re.match(r"^[QP]\d+$", q)})
    out: Dict[str, dict] = {}
    for i in range(0, len(unique), 50):
        batch = "|".join(unique[i : i + 50])
        url = (
            f"{WIKIDATA_API}?action=wbgetentities&ids={batch}"
            f"&props={urllib.parse.quote(props)}&languages={languages}&format=json"
        )
        res = http_get_json(url)
        out.update(res.get("entities", {}))
        if i + 50 < len(unique):
            time.sleep(0.15)
    return out


def get_claim_item_ids(entity: dict, prop: str) -> List[str]:
    vals: List[str] = []
    for c in entity.get("claims", {}).get(prop, []):
        ms = c.get("mainsnak", {})
        if ms.get("snaktype") == "value":
            v = ms.get("datavalue", {}).get("value")
            if isinstance(v, dict) and "id" in v:
                vals.append(v["id"])
    return vals


def get_claim_strings(entity: dict, prop: str, include_deprecated: bool = True) -> List[str]:
    vals: List[str] = []
    for c in entity.get("claims", {}).get(prop, []):
        if not include_deprecated and c.get("rank") == "deprecated":
            continue
        ms = c.get("mainsnak", {})
        if ms.get("snaktype") == "value":
            v = ms.get("datavalue", {}).get("value")
            if isinstance(v, str):
                vals.append(v)
    return vals


def get_entity_label(entity: dict, lang: str = "en") -> str:
    labels = entity.get("labels", {})
    if lang in labels:
        return labels[lang]["value"]
    alt = "de" if lang == "en" else "en"
    if alt in labels:
        return labels[alt]["value"]
    return ""


def get_entity_desc(entity: dict, lang: str = "en") -> str:
    descs = entity.get("descriptions", {})
    if lang in descs:
        return descs[lang]["value"]
    alt = "de" if lang == "en" else "en"
    if alt in descs:
        return descs[alt]["value"]
    return ""


def fetch_page_revision_info(page_title: str) -> dict:
    url = (
        f"{DEWIKI_API}?action=query&titles={urllib.parse.quote(page_title)}"
        f"&prop=revisions&rvlimit=1&rvprop=ids|timestamp|user|comment&format=json"
    )
    pages = http_get_json(url).get("query", {}).get("pages", {})
    for p in pages.values():
        revs = p.get("revisions", [])
        if revs:
            return revs[0]
    return {}


def fetch_snapshot(refresh: bool = False) -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not refresh and SNAPSHOT_PATH.exists():
        return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))

    print(f"Fetching live warnings from {WARN_PAGE} ...")
    section_line, warnings = fetch_warn_section()
    rev_info = fetch_page_revision_info(WARN_PAGE)

    all_qids = set()
    for w in warnings:
        if w["qid"]:
            all_qids.add(w["qid"])
        all_qids.update(w["other_qids"])

    print(f"Parsed {len(warnings)} warnings ({section_line}); fetching {len(all_qids)} Wikidata entities ...")
    entities = fetch_entities(sorted(all_qids))

    # Collect target QIDs for P31, P279, P688, P703, and P2241 qualifiers
    target_qids = set()
    for ent in entities.values():
        for prop in ("P31", "P279", "P688", "P703"):
            target_qids.update(get_claim_item_ids(ent, prop))
        for c in ent.get("claims", {}).get("P231", []):
            for q_snak in c.get("qualifiers", {}).get("P2241", []):
                if q_snak.get("snaktype") == "value":
                    v = q_snak.get("datavalue", {}).get("value", {})
                    if isinstance(v, dict) and "id" in v:
                        target_qids.add(v["id"])

    print(f"Resolving labels for {len(target_qids)} referenced target QIDs ...")
    label_entities = fetch_entities(sorted(target_qids), props="labels", languages="en|de")
    target_labels = {
        qid: {
            "en": ent.get("labels", {}).get("en", {}).get("value", ""),
            "de": ent.get("labels", {}).get("de", {}).get("value", ""),
        }
        for qid, ent in label_entities.items()
    }

    snapshot = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source_page": WARN_PAGE,
        "section_line": section_line,
        "revision": rev_info,
        "warning_count": len(warnings),
        "warnings": warnings,
        "entities": entities,
        "target_labels": target_labels,
    }
    SNAPSHOT_PATH.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved snapshot to {SNAPSHOT_PATH}")
    return snapshot


# --- Cached PubChem PUG REST helpers ---

def _load_pubchem_cache() -> dict:
    if PUBCHEM_CACHE_PATH.exists():
        return json.loads(PUBCHEM_CACHE_PATH.read_text(encoding="utf-8"))
    return {"by_cid": {}, "by_cas": {}, "synonyms_by_cid": {}}


def _save_pubchem_cache(cache: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PUBCHEM_CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def fetch_pubchem_by_cids(cids: Sequence[str], refresh: bool = False) -> Dict[str, Optional[dict]]:
    cache = _load_pubchem_cache()
    by_cid = cache.setdefault("by_cid", {})
    clean_cids = sorted({str(c).strip() for c in cids if str(c).strip().isdigit()})
    missing = [c for c in clean_cids if refresh or c not in by_cid]

    props = "InChIKey,IsomericSMILES,ConnectivitySMILES,MolecularFormula,Title"
    for i in range(0, len(missing), 40):
        batch = missing[i : i + 40]
        url = f"{PUBCHEM_BASE}/compound/cid/{','.join(batch)}/property/{props}/JSON"
        try:
            res = http_get_json(url, retries=3, backoff=1.0, timeout=25)
            found = set()
            for row in res.get("PropertyTable", {}).get("Properties", []):
                cid_str = str(row["CID"])
                # Normalize SMILES fields across PubChem API versions
                by_cid[cid_str] = {
                    "CID": cid_str,
                    "InChIKey": row.get("InChIKey", ""),
                    "IsomericSMILES": row.get("IsomericSMILES") or row.get("SMILES", ""),
                    "ConnectivitySMILES": row.get("ConnectivitySMILES", ""),
                    "MolecularFormula": row.get("MolecularFormula", ""),
                    "Title": row.get("Title", ""),
                }
                found.add(cid_str)
            for c in batch:
                if c not in found:
                    by_cid[c] = None
        except urllib.error.HTTPError as e:
            if e.code == 404:
                for c in batch:
                    by_cid[c] = None
            else:
                raise
        except RuntimeError:
            # Fallback individually for transient partial batch errors
            for c in batch:
                try:
                    u1 = f"{PUBCHEM_BASE}/compound/cid/{c}/property/{props}/JSON"
                    r1 = http_get_json(u1, retries=2, backoff=1.0, timeout=20)
                    rows = r1.get("PropertyTable", {}).get("Properties", [])
                    if rows:
                        row = rows[0]
                        by_cid[c] = {
                            "CID": str(row["CID"]),
                            "InChIKey": row.get("InChIKey", ""),
                            "IsomericSMILES": row.get("IsomericSMILES") or row.get("SMILES", ""),
                            "ConnectivitySMILES": row.get("ConnectivitySMILES", ""),
                            "MolecularFormula": row.get("MolecularFormula", ""),
                            "Title": row.get("Title", ""),
                        }
                    else:
                        by_cid[c] = None
                except urllib.error.HTTPError as e2:
                    if e2.code == 404:
                        by_cid[c] = None
                    else:
                        by_cid[c] = {"error": f"HTTP {e2.code}"}
                except Exception as e2:
                    by_cid[c] = {"error": str(e2)}
                time.sleep(0.25)
        time.sleep(0.25)

    if missing:
        _save_pubchem_cache(cache)
    return {c: by_cid.get(c) for c in clean_cids}


def fetch_pubchem_by_cas(cas_list: Sequence[str], refresh: bool = False) -> Dict[str, List[dict]]:
    cache = _load_pubchem_cache()
    by_cas = cache.setdefault("by_cas", {})
    clean_cas = sorted({c.strip() for c in cas_list if c and re.match(r"^\d+-\d+-\d$", c.strip())})
    missing = [c for c in clean_cas if refresh or c not in by_cas]

    props = "InChIKey,IsomericSMILES,ConnectivitySMILES,MolecularFormula,Title"
    for idx, cas in enumerate(missing, start=1):
        url = f"{PUBCHEM_BASE}/compound/name/{urllib.parse.quote(cas)}/property/{props}/JSON"
        try:
            res = http_get_json(url, retries=3, backoff=1.0, timeout=20)
            rows = []
            for row in res.get("PropertyTable", {}).get("Properties", []):
                rows.append(
                    {
                        "CID": str(row["CID"]),
                        "InChIKey": row.get("InChIKey", ""),
                        "IsomericSMILES": row.get("IsomericSMILES") or row.get("SMILES", ""),
                        "ConnectivitySMILES": row.get("ConnectivitySMILES", ""),
                        "MolecularFormula": row.get("MolecularFormula", ""),
                        "Title": row.get("Title", ""),
                    }
                )
            by_cas[cas] = rows
        except urllib.error.HTTPError as e:
            if e.code == 404:
                by_cas[cas] = []
            else:
                by_cas[cas] = [{"error": f"HTTP {e.code}"}]
        except Exception as e:
            by_cas[cas] = [{"error": str(e)}]
        if idx % 15 == 0:
            _save_pubchem_cache(cache)
            print(f"  PubChem CAS lookup progress: {idx}/{len(missing)}")
        time.sleep(0.25)

    if missing:
        _save_pubchem_cache(cache)
    return {c: by_cas.get(c, []) for c in clean_cas}


def fetch_pubchem_synonyms(cid: str, refresh: bool = False) -> List[str]:
    cache = _load_pubchem_cache()
    syns_map = cache.setdefault("synonyms_by_cid", {})
    cid = str(cid).strip()
    if not refresh and cid in syns_map:
        return syns_map[cid]
    url = f"{PUBCHEM_BASE}/compound/cid/{cid}/synonyms/JSON"
    try:
        res = http_get_json(url, retries=3, backoff=1.0, timeout=20)
        syns = res.get("InformationList", {}).get("Information", [{}])[0].get("Synonym", [])
    except urllib.error.HTTPError as e:
        if e.code == 404:
            syns = []
        else:
            raise
    syns_map[cid] = syns
    _save_pubchem_cache(cache)
    time.sleep(0.25)
    return syns


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch live ChemoBot warnings and Wikidata snapshot")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--refresh", action="store_true", help="Force live refetch (default)")
    group.add_argument("--cached", action="store_true", help="Reuse cached data/snapshot.json")
    args = parser.parse_args()

    refresh = not args.cached
    snap = fetch_snapshot(refresh=refresh)
    from collections import Counter

    cats = Counter(w["category"] for w in snap["warnings"])
    print(f"Snapshot ready: {snap['warning_count']} warnings at {snap['fetched_at']}")
    for k, v in cats.most_common():
        print(f"  {v:4d}  {k}")


if __name__ == "__main__":
    main()
