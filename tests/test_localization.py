import json
from pathlib import Path
import re
import unittest

from tools.sync_localization import LANGUAGES, START, END, generated_block, load_catalog

ROOT = Path(__file__).resolve().parents[1]


class LocalizationTests(unittest.TestCase):
    def test_all_languages_and_placeholders_are_complete(self):
        rows = load_catalog()
        self.assertGreaterEqual(len(rows), 200)
        for row in rows.values():
            self.assertEqual(set(LANGUAGES), set(row))

    def test_embedded_catalog_matches_translation_source(self):
        source = (ROOT / "src/orion/ui/lobby/MultiplayerPageUI.as").read_text(encoding="utf-8")
        begin = source.index(START)
        finish = source.index(END, begin) + len(END)
        self.assertEqual(generated_block(load_catalog()), source[begin:finish])

    def test_localized_source_references_exist(self):
        rows = load_catalog()
        paths = [*ROOT.joinpath("src").rglob("*.as"), *ROOT.joinpath("patches").rglob("*.patch")]
        pattern = re.compile(r'\b(?:MultiplayerPageUI\.)?loc\(\s*("(?:\\.|[^"\\])*")(?=\s*[,\)])')
        for path in paths:
            source = path.read_text(encoding="utf-8")
            if path.suffix == ".patch":
                source = "\n".join(line[1:] for line in source.splitlines() if line.startswith("+") and not line.startswith("+++"))
            for match in pattern.finditer(source):
                key = json.loads(match.group(1).replace("\\'", "'"))
                self.assertIn(key, rows, f"Missing translation referenced by {path}: {key}")


if __name__ == "__main__":
    unittest.main()
