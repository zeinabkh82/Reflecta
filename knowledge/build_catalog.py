"""Import local topics or register one new document without overwriting edits."""
import argparse
import json

from .catalog_io import Catalog, digest, document, manual_document, read, source_rows


def new_article(doc, category, topic):
    url = doc["url"]
    return dict(
        schema_version=1, id=doc["id"], title=doc["title"], language="fa",
        text_sha256=digest(doc["text"]),
        source=dict(type="manual" if url.startswith("manual:") else "web", url=url),
        classification=dict(category=category, topic=topic, tags=[],
                            related_emotions=[], related_topics=[]),
        enrichment=dict(summary=None, keywords=[], exercises=[], writing_prompts=[]),
        review=dict(status="pending_review", notes=""), extensions={},
    )


def import_topics(catalog):
    rows = read(catalog.root / "metadata" / "topics.suggested.json")
    allowed = {r["id"]: r["url"] for r in source_rows(catalog)}
    seen = set()
    created = 0
    for row in rows:
        uid = row["id"]
        if uid in seen or allowed.get(uid) != row["url"]:
            raise ValueError(f"{uid}: duplicate or missing source")
        seen.add(uid)
        doc = document(catalog.root, row)
        if row["text_sha256"] != digest(doc["text"]):
            raise ValueError(f"{uid}: stale topic data")
        if uid in catalog.articles:
            catalog.check_document(doc)
        else:
            created += catalog.add(new_article(doc, row["category"], row["topic"]))
    return created


def refresh_text(catalog, uid):
    """Explicitly acknowledge new text, retaining authored metadata for review."""
    row = next((r for r in source_rows(catalog) if r["id"] == uid), None)
    if row is None or uid not in catalog.articles:
        raise ValueError(f"{uid}: missing local source or catalog entry")
    doc = document(catalog.root, row)
    article = catalog.articles[uid]
    if doc["url"] != article["source"]["url"]:
        raise ValueError(f"{uid}: source mismatch")
    new_hash = digest(doc["text"])
    if article["text_sha256"] == new_hash:
        return
    article["text_sha256"] = new_hash
    article["review"]["status"] = "pending_review"
    catalog.validate(uid, article)
    path = catalog.directory / f"{uid}.json"
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(article, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    print(f"{uid}: updated digest. Recheck metadata and any pilot selections.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--refresh-text", metavar="ID", help="Accept changed text and reset review")
    source.add_argument("--manual", metavar="SLUG", help="Read documents/manual/SLUG.txt")
    source.add_argument("--web", metavar="ID", help="Use a REVIEW record from clean_v1")
    parser.add_argument("--title")
    parser.add_argument("--category")
    parser.add_argument("--topic")
    args = parser.parse_args()
    catalog = Catalog()
    if args.refresh_text:
        return refresh_text(catalog, args.refresh_text)
    if args.manual is None and args.web is None:
        if args.title or args.category or args.topic:
            parser.error("Choose --manual or --web")
        created = import_topics(catalog)
    else:
        if not args.category or not args.topic:
            parser.error("Provide --category and --topic")
        if args.manual is not None:
            if not args.title:
                parser.error("Provide --title for a manual document")
            doc = manual_document(catalog.root, "manual:" + args.manual, args.title)
        else:
            row = next((r for r in source_rows(catalog) if r["id"] == args.web
                        and not r["url"].startswith("manual:")), None)
            if not row:
                parser.error("Unknown REVIEW source")
            doc = document(catalog.root, row)
        created = int(catalog.add(new_article(doc, args.category, args.topic)))
        print(doc["id"])
    print(f"Created: {created}. Total: {len(catalog.articles)}. Existing files preserved.")


if __name__ == "__main__":
    main()
