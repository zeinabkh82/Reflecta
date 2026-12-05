"""Local, rule-based emotion analysis for Persian journal entries."""

from dataclasses import dataclass
import re
import unicodedata


_CUES = {
    "joy": (
        "خوشحال", "خوشحالم", "خوشحال شدم", "ذوق دارم", "ذوق کردم", "لذت بردم",
    ),
    "sadness": (
        "ناراحت", "ناراحتم", "ناراحت شدم", "غمگین", "غمگینم", "دلم گرفته",
    ),
    "worry": (
        "نگران", "نگرانم", "استرس دارم", "می‌ترسم", "ترسیدم", "دلشوره دارم",
    ),
    "anger": (
        "عصبانی", "عصبانیم", "عصبانی شدم", "حرصم گرفت", "خشمگینم",
    ),
}
_VARIANTS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک"})
_NEGATION = re.compile(
    r"\s+(?:نیستم|نیست|نبودم|نبود|نمی\s+شم|نمی\s+شوم|نشدم|نشده\s+ام)\b"
)


def _normalize_piece(piece: str) -> str:
    return "".join(
        " " if char.isspace() or char == "\u200c" else char
        for char in unicodedata.normalize("NFKC", piece).translate(_VARIANTS)
        if unicodedata.category(char) != "Mn" and char != "\u0640"
    )


def _pattern(phrases: tuple[str, ...]) -> re.Pattern[str]:
    ordered = sorted(map(_normalize_piece, phrases), key=len, reverse=True)
    alternatives = [r"\s+".join(map(re.escape, phrase.split())) for phrase in ordered]
    return re.compile(r"(?<!\w)(?:" + "|".join(alternatives) + r")(?!\w)")


_PATTERNS = {label: _pattern(phrases) for label, phrases in _CUES.items()}


@dataclass(frozen=True)
class Evidence:
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class Emotion:
    label: str
    evidence: tuple[Evidence, ...]


@dataclass(frozen=True)
class JournalAnalysis:
    status: str
    emotions: tuple[Emotion, ...]


def analyze_journal(text: str) -> JournalAnalysis:
    """Return detected cues with original-text offsets (end exclusive)."""
    pieces = [_normalize_piece(char) for char in text]
    normalized = "".join(pieces)
    offsets = [index for index, piece in enumerate(pieces) for _ in piece]

    if not text.strip():
        return JournalAnalysis(status="empty", emotions=())

    emotions = []
    for label, pattern in _PATTERNS.items():
        evidence = []
        for match in pattern.finditer(normalized):
            if _NEGATION.match(normalized, match.end()):
                continue
            start = offsets[match.start()]
            end = offsets[match.end() - 1] + 1
            evidence.append(Evidence(text=text[start:end], start=start, end=end))
        if evidence:
            emotions.append(Emotion(label=label, evidence=tuple(evidence)))

    if not emotions:
        status = "uncertain"
    elif len(emotions) == 1:
        status = "single"
    else:
        status = "mixed"
    return JournalAnalysis(status=status, emotions=tuple(emotions))
