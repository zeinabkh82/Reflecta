import re

from rag.embeddings import Passage, get_model, search

PASSAGE_TOKENS = 384
OVERLAP_TOKENS = 32


_SENTENCE_BREAK = re.compile(r"(?<=[.!?؟؛…])\s+|[\r\n]+")
_PERSIAN_LETTERS = str.maketrans({"ي": "ی", "ك": "ک", "ى": "ی"})


def _normalize(text):
    return " ".join(text.translate(_PERSIAN_LETTERS).casefold().split())


def _excerpt(query, text):
    sentences = [part.strip() for part in _SENTENCE_BREAK.split(text) if part.strip()]
    if len(sentences) < 2:
        return text

    phrase = _normalize(query)
    matches = [s for s in sentences if phrase in _normalize(s)]
    if len(matches) == 1:
        return matches[0]

    # Reuse the same multilingual model for paraphrases and ambiguous matches.
    candidates = [Passage(str(i), s) for i, s in enumerate(matches or sentences)]
    return search(query, candidates, top_k=1)[0].passage.text


def retrieve_journals(query, entries, *, top_k=3):
    """Return the best matching passage per journal in an owner-filtered queryset."""
    passages = []
    sources = {}
    full_texts = {}
    for entry in entries:
        if not entry.text.strip():
            continue
        full_texts[entry.pk] = entry.text.strip()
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
        excerpt = _excerpt(query, passage.text)
        results.append({
            "id": passage.id,
            "text": excerpt,
            "has_more": excerpt != full_texts[entry_id],
            "source": source,
        })
        if len(results) == top_k:
            break
    return results
