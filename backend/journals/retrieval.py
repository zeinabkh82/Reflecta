from rag.embeddings import Passage, get_model, search

PASSAGE_TOKENS = 384
OVERLAP_TOKENS = 32


def retrieve_journals(query, entries, *, top_k=3):
    """Return the best matching passage per journal in an owner-filtered queryset."""
    passages = []
    sources = {}
    for entry in entries:
        if not entry.text.strip():
            continue
        offsets = get_model().tokenizer(
            entry.text, add_special_tokens=False, return_offsets_mapping=True,
            truncation=False, verbose=False,
        )["offset_mapping"]
        for start in range(0, len(offsets), PASSAGE_TOKENS - OVERLAP_TOKENS):
            window = offsets[start:start + PASSAGE_TOKENS]
            text = entry.text[window[0][0]:window[-1][1]].strip()
            if text:
                passage_id = f"journal:{entry.pk}:{start}"
                passages.append(Passage(passage_id, text))
                sources[passage_id] = {
                    "type": "journal",
                    "entry_id": entry.pk,
                    "date": entry.created_at.isoformat(),
                }
            if start + PASSAGE_TOKENS >= len(offsets):
                break

    if not passages:
        return []
    results = []
    seen = set()
    for match in search(query, passages, top_k=len(passages)):
        passage = match.passage
        source = sources[passage.id]
        entry_id = source["entry_id"]
        if entry_id in seen:
            continue
        seen.add(entry_id)
        results.append({"id": passage.id, "text": passage.text, "source": source})
        if len(results) == top_k:
            break
    return results
