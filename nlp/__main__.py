"""Read a UTF-8 journal entry and write its analysis as JSON."""

from dataclasses import asdict
import argparse
import json
from pathlib import Path
import sys

from . import analyze_journal


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="UTF-8 text file (default: stdin)")
    args = parser.parse_args()
    try:
        if args.file is None:
            text = sys.stdin.buffer.read().decode("utf-8-sig")
        else:
            text = args.file.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        parser.error(str(error))
    output = json.dumps(asdict(analyze_journal(text)), ensure_ascii=False, indent=2)
    sys.stdout.buffer.write((output + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
