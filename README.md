# aii-fts5-memory

**Zero-Dependency SQLite FTS5 Markdown Memory Indexer & BM25 Line-Citation CLI.**

By [Aswin V (@opptunist)](https://github.com/opptunist) · Apache-2.0 License · Python 3 Standard Library Only

---

## Why This Exists

> *"Addressed text beats an opaque vector box when you can verify every hit down to `file:line`."*

Running an embedding server or daemon just to search project notes, agent logs, or Markdown knowledge packs adds memory overhead and stale-cache drift. `aii-fts5-memory` indexes all `.md` files in an ephemeral in-memory SQLite FTS5 table (`tokenize='porter unicode61'`) per invocation, runs `AND*` with `OR*` fallback over `bm25(fts)`, and prints exact `file:line` citations.

---

## Quickstart

Zero external dependencies (`Python 3.8+`):

```bash
# Search Markdown files with exact file:line citations
python fts5_recall.py --dir ./docs --path "sufficiency certified precision"

# Inspect index coverage without running a query
python fts5_recall.py --dir ./docs --stats

# Run unit tests
python -m unittest discover -s tests -v
```
