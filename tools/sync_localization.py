"""Validate the seven-language mod catalog and embed it in the AS3 source."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("en", "ru", "fr", "es", "vi", "ti", "zh")
START = "         // BEGIN GENERATED LOCALIZATION\n"
END = "         // END GENERATED LOCALIZATION\n"


def load_catalog():
    catalog = json.loads((ROOT / "locales/mod-ui.json").read_text(encoding="utf-8"))
    if tuple(catalog["languages"]) != LANGUAGES:
        raise ValueError("Unexpected supported languages")
    for key, row in catalog["strings"].items():
        if set(row) != set(LANGUAGES) or any(not isinstance(value, str) or not value for value in row.values()):
            raise ValueError("Incomplete translation: " + key)
        placeholders = set(re.findall(r"\{\d+\}", row["en"]))
        if any(set(re.findall(r"\{\d+\}", value)) != placeholders for value in row.values()):
            raise ValueError("Translation placeholder mismatch: " + key)
    return catalog["strings"]


def generated_block(rows):
    encoded = json.dumps(rows, ensure_ascii=False, indent=3)
    encoded = "\n".join("         " + line for line in encoded.splitlines())
    return START + "         _LOC = " + encoded.lstrip() + ";\n" + END


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source = ROOT / "src/orion/ui/lobby/MultiplayerPageUI.as"
    text = source.read_text(encoding="utf-8")
    begin = text.index(START)
    finish = text.index(END, begin) + len(END)
    expected = generated_block(load_catalog())
    if args.check:
        if text[begin:finish] != expected:
            raise SystemExit("AS3 translations are stale; run tools/sync_localization.py")
    else:
        source.write_text(text[:begin] + expected + text[finish:], encoding="utf-8", newline="\n")
    print(f"Validated {len(load_catalog())} strings in all {len(LANGUAGES)} languages.")


if __name__ == "__main__":
    main()
