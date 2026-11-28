"""Load the template YAML files into the database (task 2.6), upserting by slug.

Run from backend/ after alembic upgrade head:
    python -m scripts.load_templates            load new and changed files
    python -m scripts.load_templates --force    reload every file

All files are validated first; if one fails, nothing is written. New templates are
published; existing ones keep the status the admin gave them. When anything was created or
updated, the can-become links (task 4.6) are rebuilt for every listing.
"""

import argparse
import sys
from pathlib import Path

from app.db.session import SessionLocal
from app.services.listing_links import refresh_links
from app.services.template_loader import TemplateLoadError, load_templates
from app.services.template_spec import TEMPLATES_DIR


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=TEMPLATES_DIR)
    ap.add_argument("--force", action="store_true", help="reload files whose content is unchanged")
    args = ap.parse_args(argv)

    with SessionLocal() as db:
        try:
            report = load_templates(db, args.dir, force=args.force)
        except TemplateLoadError as exc:
            print(exc)
            return 1
        links = refresh_links(db) if report.created or report.updated else None
    for label, slugs in (("created", report.created), ("updated", report.updated),
                         ("unchanged", report.unchanged)):
        if slugs:
            print(f"{label:9} {', '.join(slugs)}")
    print(f"{report.total} templates loaded.")
    if links is not None:
        print(f"Rebuilt {links['links']} listing-project links across {links['templates']} published templates.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
