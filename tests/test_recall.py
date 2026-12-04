"""Unit tests for aii-fts5-memory zero-dependency FTS5 recall."""

import os
import tempfile
import unittest

from fts5_recall import build_index, collect_markdown_files, extract_terms, main, search_fts


class TestFTS5Recall(unittest.TestCase):
    def test_extract_terms_filters_stop_words(self):
        ws = extract_terms("Why did we retire the old benchmark in 2026?")
        self.assertEqual(ws, ["retire", "old", "benchmark", "2026"])

    def test_indexes_and_ranks_markdown_with_line_citations(self):
        with tempfile.TemporaryDirectory() as tmp:
            doc_a = os.path.join(tmp, "architecture.md")
            doc_b = os.path.join(tmp, "notes.md")
            with open(doc_a, "w", encoding="utf-8") as fh:
                fh.write("# Architecture\n\nSufficiency gate reached 76.2% certified precision.\n")
            with open(doc_b, "w", encoding="utf-8") as fh:
                fh.write("# Notes\n\nShopping list items and groceries.\n")

            files = collect_markdown_files(tmp)
            self.assertEqual(len(files), 2)
            con, row_count = build_index(files)
            self.assertEqual(row_count, 3)  # "# Notes" is < 8 chars so skipped by design

            hits, used_terms = search_fts(con, "sufficiency certified precision", limit=5)
            self.assertEqual(used_terms, ["sufficiency", "certified", "precision"])
            self.assertEqual(len(hits), 1)
            self.assertTrue(hits[0][0].endswith("architecture.md"))
            self.assertEqual(hits[0][1], 3)

            rc_stats = main(["--dir", tmp, "--stats"])
            self.assertEqual(rc_stats, 0)
            rc_hit = main(["--dir", tmp, "--path", "sufficiency", "precision"])
            self.assertEqual(rc_hit, 0)
            rc_miss = main(["--dir", tmp, "nonexistent_token_xyz"])
            self.assertEqual(rc_miss, 1)


if __name__ == "__main__":
    unittest.main()
