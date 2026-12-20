"""Shared metadata and local article readers. Article bodies stay outside Git."""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def source_id(url):
    return "FA-" + digest(url)[:12]


class Catalog:
    def __init__(self, root=ROOT):
        self.root = root
        folder = root / "catalog"
        self.directory = folder / "articles"
        schema = read(folder / "schema.json")
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema)
        self.categories = read(folder / "categories.json")
        if (not isinstance(self.categories, list) or not self.categories
                or any(not isinstance(c, str) or not c.strip() for c in self.categories)
                or len(set(self.categories)) != len(self.categories)):
            raise ValueError("Invalid or duplicate categories")
        self.articles = {}
        for path in sorted(self.directory.glob("*.json")):
            article = read(path)
            self.validate(path.stem, article)
            self.articles[path.stem] = article

    def validate(self, uid, article):
        error = next(self.validator.iter_errors(article), None)
        if error:
            raise ValueError(f"{uid} {error.json_path}: {error.message}")
        source = article["source"]
        if uid != article["id"] or uid != source_id(source["url"]):
            raise ValueError(f"{uid}: filename, id and source must agree")
        if source["type"] == "web":
            url = urlsplit(source["url"])
            if not url.hostname or url.username is not None:
                raise ValueError(f"{uid}: invalid public URL")
        if article["classification"]["category"] not in self.categories:
            raise ValueError(f"{uid}: category missing from categories.json")

    def add(self, article):
        """Create only. Never regenerate a collaborator's annotations."""
        uid = article["id"]
        self.validate(uid, article)
        existing = self.articles.get(uid)
        if existing:
            if (existing["source"]["url"] != article["source"]["url"]
                    or existing["text_sha256"] != article["text_sha256"]):
                raise ValueError(f"{uid}: content changed, review before updating metadata")
            return False
        self.directory.mkdir(parents=True, exist_ok=True)
        with (self.directory / f"{uid}.json").open("x", encoding="utf-8") as file:
            json.dump(article, file, ensure_ascii=False, indent=2)
            file.write("\n")
        self.articles[uid] = article
        return True

    def check_document(self, doc):
        uid = doc["id"]
        article = self.articles[uid]
        if (doc["url"] != article["source"]["url"]
                or digest(doc["text"]) != article["text_sha256"]):
            raise ValueError(f"{uid}: document changed, review before updating metadata")
        return article


def manual_document(root, url, title):
    if not re.fullmatch(r"manual:[a-z0-9][a-z0-9_-]{0,79}", url):
        raise ValueError("Expected manual:<slug> with lowercase Latin letters, digits, - or _")
    path = root / "documents" / "manual" / (url[7:] + ".txt")
    text = path.read_text(encoding="utf-8-sig").strip()
    if not text:
        raise ValueError(f"Empty manual document: {path}")
    paragraphs = re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", text)
    return dict(id=source_id(url), title=title, url=url, text="\n\n".join(paragraphs),
                source_blocks=list(range(1, len(paragraphs) + 1)),
                flags=["manual"], review_blocks={})


def document(root, row):
    uid = row["id"]
    if not re.fullmatch(r"FA-[0-9a-f]{12}", uid) or source_id(row["url"]) != uid:
        raise ValueError(f"Invalid source ID: {uid}")
    if row["url"].startswith("manual:"):
        return manual_document(root, row["url"], row["title"])
    doc = read(root / "processed" / "clean_v1" / f"{uid}.json")
    if doc["id"] != uid or doc["url"] != row["url"] or not doc["text"].strip():
        raise ValueError(f"Check document: {uid}")
    return doc


def source_rows(catalog):
    """Use only the current extraction batch and locally available manual files."""
    root = catalog.root
    manifest = root / "processed" / "clean_v1" / "manifest.json"
    if manifest.exists():
        for row in read(manifest)["records"]:
            if row["status"] == "REVIEW":
                yield row
    for article in catalog.articles.values():
        source = article["source"]
        if source["type"] == "manual":
            slug = source["url"][7:]
            if (root / "documents" / "manual" / f"{slug}.txt").is_file():
                yield dict(id=article["id"], title=article["title"], url=source["url"])
