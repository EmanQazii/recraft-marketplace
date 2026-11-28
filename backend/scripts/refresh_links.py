"""Rebuild the can-become links (task 4.6) for every listing against every published template.

Run from backend/:  python -m scripts.refresh_links
Listings also refresh their own links when they go live; run this after publishing or
editing templates, or on a schedule.
"""

from app.db.session import SessionLocal
from app.services.listing_links import refresh_links


def main() -> None:
    with SessionLocal() as db:
        counts = refresh_links(db)
    print(f"Refreshed can-become links: {counts['links']} links across {counts['templates']} published templates.")


if __name__ == "__main__":
    main()
