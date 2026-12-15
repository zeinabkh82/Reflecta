"""Run the synthetic Persian retrieval benchmark without touching user data."""
import json
from pathlib import Path

from .embeddings import DIMENSIONS, Passage, embed, search


def main():
    fixture = json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8-sig"))
    vectors = embed(["نمونه آزمایشی فارسی"])
    assert vectors.shape == (1, DIMENSIONS)
    import numpy as np

    assert np.isfinite(vectors).all()
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
    hits = 0
    for question in fixture["questions"]:
        passages = [
            Passage(entry["id"], entry["text"])
            for entry in fixture["journals"]
            if entry["user"] == question["user"]
        ]
        results = search(question["query"], passages, top_k=3)
        ids = [result.passage.id for result in results]
        assert set(ids) <= {passage.id for passage in passages}
        hit = bool(set(ids) & set(question["expected"]))
        hits += hit
        print(f"{question['user']}: {question['query']}")
        print(f"  expected={question['expected']} actual={[(r.passage.id, round(r.score, 4)) for r in results]}")
    total = len(fixture["questions"])
    print(f"Hit@3: {hits}/{total}")


if __name__ == "__main__":
    main()
