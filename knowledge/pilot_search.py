"""Local Reflecta retrieval check. Run from repo root: python -m knowledge.pilot_search"""
import hashlib
import json
from pathlib import Path

from rag.embeddings import embed

ROOT = Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def selected_chunks():
    decisions = read(ROOT / "metadata" / "pilot_review.json")
    chunks = []
    for uid, item in decisions.items():
        if item["decision"] != "local_test":
            continue
        if uid != item["id"] or Path(uid).name != uid:
            raise ValueError("Invalid source ID")
        doc = read(ROOT / "processed" / "clean_v1" / (uid + ".json"))
        digest = hashlib.sha256(doc["text"].encode("utf-8")).hexdigest()
        blocks = dict(zip(doc["source_blocks"], doc["text"].split("\n\n"), strict=True))
        text = "\n".join(blocks[n] for n in item["blocks"])
        if (doc["id"] != uid or digest != item["text_sha256"]
                or text != item["text"] or item["url"] != doc["url"]):
            raise ValueError("Source changed. Review again: " + uid)
        chunks.append(item)
    return chunks

def main():
    import numpy as np
    chunks = selected_chunks()
    if len(chunks) < 2:
        raise SystemExit("Need at least two local_test excerpts for comparison.")
    print("Selected chunks:", len(chunks), flush=True)
    for c in chunks:
        print(c["topic"], c["blocks"])
    print("Loading E5...", flush=True)
    passages = embed([c["text"] for c in chunks])
    questions = embed([c["query"] for c in chunks], query=True)
    print("Passage vectors:", passages.shape)
    scores = questions @ passages.T
    if not np.isfinite(scores).all():
        raise ValueError("Invalid similarity score")
    correct = 0
    for i, row in enumerate(scores):
        print("\n", chunks[i]["query"])
        ranking = np.argsort(-row)
        for j in ranking:
            print(f"{row[j]:.4f}", chunks[j]["topic"])
        passed = ranking[0] == i and row[ranking[0]] > row[ranking[1]]
        correct += int(passed)
        print("PASS" if passed else "CHECK")
    print(f"Top-1: {correct}/{len(chunks)}")

if __name__ == "__main__":
    main()
