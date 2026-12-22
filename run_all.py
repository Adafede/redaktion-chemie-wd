"""Run the full Redaktion Chemie Wikidata warnings triage pipeline."""

from __future__ import annotations

import argparse
import sys

import fetch_warnings
import triage_cas
import triage_genes
import triage_types
import verify_outputs


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Redaktion Chemie warnings triage pipeline and verify outputs."
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--refresh", action="store_true", help="Fetch fresh live data from dewiki & Wikidata")
    group.add_argument("--cached", action="store_true", help="Reuse cached data/snapshot.json (default)")
    args = parser.parse_args()

    refresh = bool(args.refresh)
    print(f"=== Step 1/5: fetch_warnings (refresh={refresh}) ===")
    fetch_warnings.fetch_snapshot(refresh=refresh)

    print("\n=== Step 2/5: triage_types ===")
    triage_types.run(refresh=False)

    print("\n=== Step 3/5: triage_cas ===")
    triage_cas.run(refresh=False)

    print("\n=== Step 4/5: triage_genes ===")
    triage_genes.run(refresh=False)

    print("\n=== Step 5/5: verify_outputs ===")
    ok = verify_outputs.run_all_checks(use_live_wikidata=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
