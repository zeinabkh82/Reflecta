import re
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

from . import retrieval


class ExcerptTests(unittest.TestCase):
    def test_literal_matches_preserve_original_spelling(self):
        for query, text, expected in [
            ("نگران", "من نگرانم. الان دارم درس می‌خوانم.", "من نگرانم."),
            ("كتاب", "صبح شد؟کتاب خواندم.", "کتاب خواندم."),
            ("می روم", "بیدار شدم.\nبه دانشگاه می‌روم.", "به دانشگاه می‌روم."),
            ("TRAIN", "We went home. My train was late!", "My train was late!"),
        ]:
            with self.subTest(query=query):
                self.assertEqual(retrieval._excerpt(query, text, text), expected)

    def test_long_dictation(self):
        text = "صبح " * 85 + "مسیر کوهستان " + "عصر " * 90
        excerpt = retrieval._excerpt("مسیر کوهستان", text[:200], text)
        self.assertIn("مسیر کوهستان", excerpt)
        self.assertIn(excerpt, text)
        self.assertLessEqual(len(excerpt), 240)

    def test_no_spaces(self):
        parts = list(retrieval._preview_parts("الف" * 1000))
        self.assertTrue(all(0 < len(part) <= 240 for part in parts))

    @patch.object(retrieval, "search")
    def test_semantic_selection_and_repeated_keywords(self, search):
        def rank(query, candidates, top_k):
            return [SimpleNamespace(passage=candidates[-1])]
        search.side_effect = rank
        text = "امروز به سفر رفتم. سفر با قطار راحت بود."
        for query in ("سفر", "وسیله رفت و آمد"):
            self.assertEqual(retrieval._excerpt(query, text, text), "سفر با قطار راحت بود.")

    @patch.object(retrieval, "search")
    @patch.object(retrieval, "get_model")
    def test_toggle_only_when_more_text_exists(self, model, search):
        def tokenize(text, **kwargs):
            return {"offset_mapping": [m.span() for m in re.finditer(r"\S+", text)]}
        model.return_value.tokenizer = tokenize
        search.side_effect = lambda query, passages, top_k: [
            SimpleNamespace(passage=p, score=0.9) for p in passages
        ]
        entries = [
            SimpleNamespace(pk=i, created_at=datetime.now(timezone.utc), text=text)
            for i, text in enumerate(["  ", "باران آمد.", "باران آمد. خانه ماندم."])
        ]
        results = retrieval.retrieve_journals("باران", entries)
        self.assertEqual([r["has_more"] for r in results], [False, True])
        self.assertEqual([r["source"]["entry_id"] for r in results], [1, 2])

    @patch.object(retrieval, "search")
    @patch.object(retrieval, "get_model")
    def test_filter_ranked_results(self, model, search):
        def tokenize(text, **kwargs):
            return {"offset_mapping": [(0, len(text))]}

        model.return_value.tokenizer = tokenize
        entries = [
            SimpleNamespace(pk=i, created_at=datetime.now(timezone.utc), text=text)
            for i, text in enumerate(["ارائه داشتم.", "فیلم دیدم.", "خوابیدم."])
        ]
        for query, scores, expected in [
            ("«سخنرانی»", [0.83, 0.81, 0.79], [0]),
            ("تعطیلات", [0.77, 0.75, 0.73], []),
            ("فعالیت", [0.89, 0.88, 0.85], [0, 1]),
            ("«فیلم»", [0.78, 0.76, 0.71], [1]),
            ("ورزش", [0.86, 0.85, 0.85], [0, 1, 2]),
        ]:
            with self.subTest(query=query, scores=scores):
                search.return_value = [
                    SimpleNamespace(passage=retrieval.Passage(f"journal:{i}:0", entry.text),
                                    score=scores[i])
                    for i, entry in enumerate(entries)
                ]
                results = retrieval.retrieve_journals(query, entries)
                self.assertEqual([r["source"]["entry_id"] for r in results], expected)
                self.assertEqual(search.call_args.args[0], query.strip("«»"))

    def test_time_and_topic_outweigh_shared_word(self):
        for query, text, expected in [
            ("چرا تا دیروقت بیدار ماندم؟",
             "صبح با صدای گوشی بیدار شدم. دیشب تا ساعت سه بیدار بودم و روی پروژه کار کردم.",
             "دیشب تا ساعت سه بیدار بودم و روی پروژه کار کردم."),
            ("چرا تا دیر وقت کار کردم؟",
             "صبح کار کردم. دیشب تا ۲ کار کردم. چون گزارش عقب افتاده بود. سپس خوابیدم.",
             "دیشب تا ۲ کار کردم. چون گزارش عقب افتاده بود."),
            ("صبح کجا رفتم؟", "عصر به خانه رفتم. صبح به کتابخانه رفتم.",
             "صبح به کتابخانه رفتم."),
            ("چرا عصر ورزش کردم؟", "صبح ورزش کردم. عصر هوا خوب بود. عصر ورزش کردم.",
             "عصر ورزش کردم."),
        ]:
            with self.subTest(query=query):
                self.assertEqual(retrieval._excerpt(query, text, text), expected)

    def test_why_includes_original_following_explanation(self):
        text = "قرار را لغو کردم.\nچون اتوبوس نیامد. بعد به خانه رفتم."
        self.assertEqual(retrieval._excerpt("چرا قرار را لغو کردم؟", "قرار را لغو کردم.", text),
                         "قرار را لغو کردم.\nچون اتوبوس نیامد.")
        self.assertEqual(retrieval._excerpt("قرار", "قرار را لغو کردم.", text), "قرار را لغو کردم.")

    def test_time_alone_does_not_exclude_semantic_results(self):
        parts = ["صبح هوا سرد بود.", "در مسیر برگشت خیلی خسته بودم."]
        self.assertEqual(retrieval._time_candidates("صبح چرا انرژی نداشتم؟", parts), parts)
