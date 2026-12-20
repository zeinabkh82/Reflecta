"""Offline catalog and pilot regression tests. No web access or E5 required."""
from pathlib import Path
import json
import shutil
import tempfile
import unittest
from unittest.mock import patch

from . import categorize_articles, chunk_articles
from .build_catalog import import_topics, new_article, refresh_text
from .catalog_io import Catalog, ROOT, digest, manual_document, read, source_id
from .review_pilot import PICKS, restore_local_test
from .validate_catalog import validate


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "catalog").mkdir()
        for filename in ("categories.json", "schema.json"):
            shutil.copy(ROOT / "catalog" / filename, self.root / "catalog")
        self.catalog = Catalog(self.root)
        self.path = self.root / "documents" / "manual" / "sample.txt"
        self.path.parent.mkdir(parents=True)
        self.path.write_text("بند یک\n\nبند دو", encoding="utf-8")
        doc = manual_document(self.root, "manual:sample", "متن آزمایشی")
        self.article = new_article(doc, self.catalog.categories[0], "آزمایش")
        self.uid = doc["id"]

    def categorize(self):
        with patch.object(categorize_articles, "ROOT", self.root):
            categorize_articles.main()

    def test_committed_catalog(self):
        catalog = Catalog()
        validate(catalog)
        self.assertTrue({key for key, _, _ in PICKS} <= catalog.articles.keys())

    def test_repeated_import_preserves_manual_edits(self):
        self.catalog.add(self.article)
        self.categorize()
        self.article["enrichment"]["summary"] = "خلاصه"
        self.article["extensions"]["example"] = 42
        path = self.catalog.directory / f"{self.uid}.json"
        write(path, self.article)
        before = path.read_bytes()
        self.assertEqual(import_topics(Catalog(self.root)), 0)
        self.assertFalse(Catalog(self.root).add(self.article))
        self.assertEqual(path.read_bytes(), before)

    def test_manual_document_in_draft_pipeline(self):
        self.catalog.add(self.article)
        self.categorize()
        chunks, excluded = chunk_articles.build(self.root, len)
        self.assertEqual(excluded, {})
        self.assertEqual(chunks[0]["text"], self.path.read_text(encoding="utf-8"))
        self.assertFalse(chunks[0]["ready_for_index"])
        self.assertEqual(chunks[0]["status"], "pending_review")
        self.path.unlink()
        validate(Catalog(self.root))
        with self.assertRaisesRegex(ValueError, "Missing local"):
            validate(Catalog(self.root), local=True)

    def test_changed_text_requires_explicit_review(self):
        self.article["review"].update(status="approved", notes="previous notes")
        self.catalog.add(self.article)
        self.path.write_text("متن جدید", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "document changed"):
            self.categorize()
        refresh_text(self.catalog, self.uid)
        updated = Catalog(self.root)
        validate(updated, local=True)
        self.assertEqual(updated.articles[self.uid]["review"],
                         {"status": "pending_review", "notes": "previous notes"})

    def test_reject_bad_metadata_and_unsafe_paths(self):
        for field, value in (("category", "missing"), ("related_emotions", ["unknown"]),
                             ("tags", ["same", "same"]), ("topic", " ")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                with patch.dict(self.article["classification"], {field: value}):
                    self.catalog.add(self.article)
        with self.assertRaises(ValueError):
            self.catalog.validate("FA-000000000000", self.article)
        with self.assertRaises(ValueError):
            manual_document(self.root, "manual:../bad", "test")

    def test_stale_topic_requires_recategorization(self):
        self.catalog.add(self.article)
        self.categorize()
        self.article["classification"]["topic"] = "تغییر"
        write(self.catalog.directory / f"{self.uid}.json", self.article)
        with self.assertRaisesRegex(ValueError, "categorize_articles"):
            chunk_articles.build(self.root, len)
        self.categorize()
        self.assertEqual(chunk_articles.build(self.root, len)[0][0]["topic"], "تغییر")

    def test_web_import(self):
        url = "https://example.org/article"
        uid = source_id(url)
        row = dict(id=uid, url=url, status="REVIEW")
        src = self.root / "processed" / "clean_v1"
        write(src / "manifest.json", {"records": [row]})
        write(src / f"{uid}.json", dict(row, title="منبع", text="نمونه"))
        topic = dict(row, category=self.catalog.categories[0], topic="عنوان",
                     text_sha256=digest("نمونه"))
        write(self.root / "metadata" / "topics.suggested.json", [topic])
        self.assertEqual(import_topics(self.catalog), 1)
        validate(Catalog(self.root), local=True)
        self.assertNotIn("text", self.catalog.articles[uid])


class PilotTests(unittest.TestCase):
    def test_only_exact_skipped_excerpt_restored(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            uid, numbers, _ = PICKS[0]
            url = Catalog().articles[uid]["source"]["url"]
            text = "یک\n\nدو\n\nسه"
            doc = dict(id=uid, text=text, url=url, source_blocks=numbers)
            write(root / "processed" / "clean_v1" / f"{uid}.json", doc)
            item = dict(id=uid, blocks=numbers, url=url, decision="skip", ready_for_index=False,
                        text_sha256=digest(text), text=text.replace("\n\n", "\n"))
            dest = root / "metadata" / "pilot_review.json"
            original = {uid: item, "other": {"decision": "skip"}}
            write(dest, original)
            restore_local_test(root, uid)
            restore_local_test(root, uid)
            item["decision"] = "local_test"
            self.assertEqual(read(dest), original)
            item.update(text="stale", decision="skip")
            write(dest, original)
            with self.assertRaises(ValueError):
                restore_local_test(root, uid)
            self.assertEqual(read(dest), original)
