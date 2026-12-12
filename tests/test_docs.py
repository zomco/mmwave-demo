"""Catch broken local links in the delivered user and developer documentation."""

from pathlib import Path
import re
import unittest
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]


class DocumentationTests(unittest.TestCase):
    def test_local_markdown_links_resolve(self):
        documents = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]
        for document in documents:
            for target in re.findall(r"\]\(([^)\n]+)\)", document.read_text(encoding="utf-8")):
                if "://" in target or target.startswith("#"):
                    continue
                path = unquote(target.split("#", 1)[0])
                with self.subTest(document=document.relative_to(ROOT), target=target):
                    resolved = (document.parent / path).resolve()
                    self.assertTrue(resolved.is_relative_to(ROOT), "Local link escapes repository")
                    self.assertTrue(resolved.exists(), "Broken local documentation link")


if __name__ == "__main__":
    unittest.main()
