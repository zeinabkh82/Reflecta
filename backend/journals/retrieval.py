import re

from rag.embeddings import Passage, get_model, search

PASSAGE_TOKENS = 384
OVERLAP_TOKENS = 32

# Initial cosine cutoffs for multilingual-e5-small, not probabilities.
_MIN_SIMILARITY = 0.80
_MIN_ADDITIONAL_SIMILARITY = 0.84
_MAX_SCORE_GAP = 0.02


_SENTENCE_BREAK = re.compile(r"[\r\n]+|(?<=[.!?؟؛…])\s+|(?<=[!?؟؛…])(?=\w)")
_PERSIAN_LETTERS = str.maketrans({"ي": "ی", "ك": "ک", "ى": "ی", "\u200c": " "})
_MAX_PREVIEW = 240


def _normalize(text):
    return " ".join(text.translate(_PERSIAN_LETTERS).casefold().split())


def _preview_parts(text):
    """Keep short sentences intact and split long dictation into overlapping excerpts."""
    for sentence in _SENTENCE_BREAK.split(text):
        sentence = sentence.strip()
        while len(sentence) > _MAX_PREVIEW:
            end = sentence.rfind(" ", _MAX_PREVIEW // 2, _MAX_PREVIEW + 1)
            if end == -1:
                end = _MAX_PREVIEW
            yield sentence[:end].rstrip()
            # Preserve context for phrases that span two windows.
            start = sentence.rfind(" ", end - 60, end - 1)
            next_start = start + 1 if start >= 0 else end - 40
            sentence = sentence[next_start:].lstrip()
        if sentence:
            yield sentence


def _excerpt(query, passage, full_text):
    phrase = _normalize(query)
    # A literal occurrence may be outside the highest-ranked 384-token window.
    matches = [part for part in _preview_parts(full_text) if phrase in _normalize(part)]
    parts = list(dict.fromkeys(matches or _preview_parts(passage)))
    if len(parts) == 1:
        return parts[0]

    candidates = [Passage(str(i), part) for i, part in enumerate(parts)]
    return search(query, candidates, top_k=1)[0].passage.text


def retrieve_journals(query, entries, *, top_k=3):
    """Return the best matching passage per journal in an owner-filtered queryset."""
    query = query.strip().strip('«»"“”').strip()
    phrase = _normalize(query)
    if not phrase or top_k <= 0:
        return []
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
    ranked = search(query, passages, top_k=len(passages))
    literal_ids = {
        pk for pk, text in full_texts.items() if phrase in _normalize(text)
    }
    # Keep the best window per journal, prioritizing direct matches.
    best = {}
    for match in ranked:
        pk = sources[match.passage.id]["entry_id"]
        best.setdefault(pk, match)

    results = []
    best_score = ranked[0].score
    for entry_id in sorted(best, key=lambda pk: pk not in literal_ids):
        match = best[entry_id]
        if entry_id not in literal_ids:
            cutoff = _MIN_SIMILARITY
            if results:
                cutoff = max(_MIN_ADDITIONAL_SIMILARITY, best_score - _MAX_SCORE_GAP)
            if match.score < cutoff:
                continue
        passage = match.passage
        source = sources[passage.id]
        excerpt = _excerpt(query, passage.text, full_texts[entry_id])
        results.append({
            "id": passage.id,
            "text": excerpt,
            "has_more": excerpt != full_texts[entry_id],
            "source": source,
        })
        if len(results) == top_k:
            break
    return results
