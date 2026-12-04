#!/usr/bin/env python3
"""Zero-dependency SQLite FTS5 Markdown indexer and BM25 search CLI.

Indexes every Markdown file under a target directory into an in-memory SQLite
FTS5 virtual table using the Porter + Unicode61 tokenizer and returns file:line
citations ranked by BM25. No background daemon, no external dependencies, no
vector database server required.

    python fts5_recall.py --dir ./docs "sufficiency verifier precision"
    python fts5_recall.py --dir . --stats
    python fts5_recall.py --dir . --path --n 8 "quantization kernel"
"""

import argparse
import os
import re
import sqlite3
import sys

STOP = set(
    "the a an and or but if then than that this these those is are was were be been being "
    "of to in on for with by as at from into about over under how what why when where which "
    "who whom whose does do did can could should would may might will just also not more most "
    "less least such very same other another any some each both few many much own only too".split()
)


def extract_terms(query: str, cap: int = 10) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9_]+", query.lower()) if len(w) > 2 and w not in STOP][:cap]


def collect_markdown_files(root: str, skip_dirs: tuple[str, ...] = (".git", "__pycache__", "node_modules", ".venv")) -> list[str]:
    files: list[str] = []
    abs_root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(abs_root):
        dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs)
        for fn in sorted(filenames):
            if fn.endswith(".md"):
                files.append(os.path.join(dirpath, fn))
    return files


def build_index(files: list[str]) -> tuple[sqlite3.Connection, int]:
    con = sqlite3.connect(":memory:")
    con.execute(
        "CREATE VIRTUAL TABLE fts USING fts5(path UNINDEXED, line UNINDEXED, text, tokenize='porter unicode61')"
    )
    rows = 0
    for path in files:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for line_no, raw in enumerate(fh, 1):
                    text = raw.rstrip("\n")
                    if len(text.strip()) < 8:
                        continue
                    rows += 1
                    con.execute("INSERT INTO fts(path, line, text) VALUES (?,?,?)", (path, line_no, text))
        except OSError:
            continue
    return con, rows


def search_fts(con: sqlite3.Connection, query: str, limit: int = 6) -> tuple[list[tuple[str, int, str, float]], list[str]]:
    ws = extract_terms(query)
    if not ws:
        return [], []
    attempts = [" AND ".join(w + "*" for w in ws), " OR ".join(w + "*" for w in ws)]
    for expr in attempts:
        try:
            rows = con.execute(
                "SELECT path, line, text, bm25(fts) FROM fts WHERE fts MATCH ? ORDER BY bm25(fts) LIMIT ?",
                (expr, limit),
            ).fetchall()
        except sqlite3.DatabaseError:
            rows = []
        if rows:
            return rows, ws
    return [], ws


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Zero-dependency SQLite FTS5 Markdown search")
    ap.add_argument("query", nargs="*")
    ap.add_argument("--dir", default=".", help="Root directory to index (default: .)")
    ap.add_argument("--n", type=int, default=6, help="Max results (default: 6)")
    ap.add_argument("--path", action="store_true", help="Include file:line citation in output")
    ap.add_argument("--stats", action="store_true", help="Print file/line index counts and exit")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.dir)
    files = collect_markdown_files(root)
    con, rows = build_index(files)

    if args.stats:
        print(f"files_indexed={len(files)} lines_indexed={rows}")
        return 0

    if not args.query:
        print("nothing to search: pass query words or --stats")
        return 2

    q = " ".join(args.query)
    hits, ws = search_fts(con, q, args.n)
    print(f"RECALL: {q}")
    print(f"index: {len(files)} files, {rows} lines | terms: {', '.join(ws) or '(none)'}")
    if not hits:
        print("no matching line found")
        return 1

    for path, line_no, text, _score in hits:
        rel = os.path.relpath(path, root)
        head = f"{rel}:{line_no}" if args.path else rel
        body = text.strip()
        if len(body) > 160:
            body = body[:157] + "..."
        print(f"  {head:<48}  {body}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
