"""Validate the shared metadata, optionally against local article bodies."""
import argparse

from .catalog_io import Catalog, document, source_rows


def validate(catalog, local=False):
    if not catalog.articles:
        raise ValueError("Empty catalog")
    if local:
        seen = set()
        for row in source_rows(catalog):
            uid = row["id"]
            if uid in seen or uid not in catalog.articles:
                raise ValueError(f"{uid}: duplicate or missing metadata")
            catalog.check_document(document(catalog.root, row))
            seen.add(uid)
        missing = set(catalog.articles) - seen
        if missing:
            raise ValueError(f"Missing local documents: {sorted(missing)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="Require all local source texts")
    args = parser.parse_args()
    catalog = Catalog()
    validate(catalog, args.local)
    print(f"Valid: {len(catalog.articles)} articles, {len(catalog.categories)} categories.")


if __name__ == "__main__":
    main()
