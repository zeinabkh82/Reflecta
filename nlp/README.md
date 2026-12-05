# Journal emotion analysis

This first version runs locally with Python 3.9+ and uses a small Persian phrase
dictionary. It returns detected cues for joy, sadness, worry, and anger.

From the repository root:

```powershell
python -m nlp journal.txt
```

Save the input file as UTF-8. The command also accepts UTF-8 input on stdin.
In Python, use `from nlp import analyze_journal`. To serialize the result,
pass it to `dataclasses.asdict`.

| Status | Meaning |
| --- | --- |
| `empty` | Input is empty or whitespace |
| `uncertain` | No supported cue was detected |
| `single` | One emotion label was detected |
| `mixed` | More than one emotion label was detected |

Each label includes matching spans from the original text. Offsets are Python
character indices, with an exclusive end. The analyzer recognizes some common
negations immediately following a cue. Sarcasm, indirect expressions, quoted
speech, and unsupported vocabulary may produce misleading results. Outputs
describe text cues and should not be used as clinical assessments.
