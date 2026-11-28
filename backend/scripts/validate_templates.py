"""Validate the template YAML files (P1.6, section 12).

Run from backend/:
    python -m scripts.validate_templates                 every file in templates/
    python -m scripts.validate_templates path/to/x.yaml  only these files
    python -m scripts.validate_templates --db            also check category, material and
                                                         baseline slugs against the database

Checks: the structure, that formulas parse and use only the template's parameters, that
parameter ranges are consistent, and that every part has positive dimensions at the default
and at every corner of the parameter range. Exit code 1 if any file fails.
"""

import argparse
import sys
from pathlib import Path

from app.services.template_spec import TEMPLATES_DIR, check_directory, check_file, corner_points


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--db", action="store_true", help="check references against the database")
    args = ap.parse_args(argv)

    ref = None
    if args.db:
        from app.db.session import SessionLocal
        from app.services.template_loader import build_reference

        with SessionLocal() as db:
            ref = build_reference(db)

    results = [check_file(p, ref) for p in args.files] if args.files else check_directory(TEMPLATES_DIR, ref)
    if not results:
        print("No template files found.")
        return 1
    for r in results:
        name = r.path.name if r.path else "?"
        if r.ok:
            print(f"OK    {name}  ({len(r.spec.parts)} parts, {len(corner_points(r.spec))} size points checked)")
        else:
            print(f"FAIL  {name}")
            for e in r.errors:
                print(f"        {e}")
    failed = sum(not r.ok for r in results)
    print(f"\n{len(results) - failed} of {len(results)} templates valid.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
