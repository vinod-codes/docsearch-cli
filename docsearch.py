"""docsearch-cli — a local document search engine (CLI).

What it is
----------
A tiny search engine for a folder of plain-text documents (.md / .txt).
``index`` walks the folder and builds an inverted index: for every term,
which documents contain it and how often. ``search`` scores the documents
against a query with a simple TF-IDF-style score and prints the matches
ranked, with a snippet showing the query words in context.

How ranking works
-----------------
For a query term t in document d:

    score(d, t) = tf(d, t) x idf(t)
    tf(d, t)    = how many times t appears in d
    idf(t)      = log((N + 1) / (df(t) + 1)) + 1

where N is the total number of documents and df(t) is how many documents
contain t. A term that appears in many documents (like "the") gets a low
idf, so it barely moves the score; a rare term counts for more. A document
that mentions a term more often scores higher than one that mentions it
once — that is the whole point of the tf factor, and it is covered by a
test (see test_docsearch.py).

This is deliberately simple: real engines use BM25, stemming, stop-word
lists and so on. The goal here is a correct, explainable core — an
inverted index plus a scoring function — that a fresher can walk through
in an interview.

Usage
-----
    python docsearch.py index docs/                 # builds index.json
    python docsearch.py search "docker containers"  # ranked results

Only the Python standard library is used (os, re, json, math, argparse).
"""

import argparse
import json
import math
import os
import re
import sys

DEFAULT_INDEX_FILE = "index.json"
TOKEN_RE = re.compile(r"[a-z0-9]+")
SNIPPET_BEFORE = 60   # characters of context before the first match
SNIPPET_AFTER = 90    # characters of context after the first match


def tokenize(text: str) -> list[str]:
    """Lowercase words: letters and digits only, punctuation dropped."""
    return TOKEN_RE.findall(text.lower())


def build_index(folder: str) -> dict:
    """Walk ``folder`` for .md/.txt files and build the inverted index.

    Returns a dict of the form::

        {
          "total_docs": 6,
          "docs": {
              "python.md": {"terms": {"python": 12, ...}, "length": 240},
              ...
          },
          "doc_freq": {"python": 2, "docker": 1, ...},
        }

    ``terms`` maps each term to its count in that document (the tf).
    ``doc_freq`` maps each term to the number of documents containing it.
    """
    docs: dict[str, dict] = {}
    doc_freq: dict[str, int] = {}
    for root, _dirs, files in os.walk(folder):
        for name in sorted(files):
            if not (name.endswith(".md") or name.endswith(".txt")):
                continue
            path = os.path.join(root, name)
            rel = os.path.relpath(path, folder)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            terms: dict[str, int] = {}
            for token in tokenize(text):
                terms[token] = terms.get(token, 0) + 1
            docs[rel] = {"terms": terms, "length": sum(terms.values())}
            for term in terms:
                doc_freq[term] = doc_freq.get(term, 0) + 1
    return {"total_docs": len(docs), "docs": docs, "doc_freq": doc_freq}


def save_index(index: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2, sort_keys=True)


def load_index(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def idf(total_docs: int, doc_freq: int) -> float:
    """Inverse document frequency. Rare terms score higher than common ones.

    The +1s avoid division by zero and keep idf >= 1, so a term that
    appears in every document still contributes its tf to the score.
    """
    return math.log((total_docs + 1) / (doc_freq + 1)) + 1


def search(index: dict, query: str) -> list[dict]:
    """Rank documents for ``query``. Returns a list of result dicts.

    Each result: {"doc": path, "score": float, "matched_terms": [str]}.
    Sorted by score, highest first. Empty list means no matches.
    """
    query_terms = tokenize(query)
    if not query_terms:
        return []
    total_docs = index["total_docs"]
    results = []
    for doc_path, doc in index["docs"].items():
        score = 0.0
        matched = []
        for term in set(query_terms):
            count = doc["terms"].get(term, 0)
            if count:
                score += count * idf(total_docs, index["doc_freq"][term])
                matched.append(term)
        if score > 0:
            results.append(
                {"doc": doc_path, "score": round(score, 3),
                 "matched_terms": sorted(matched)}
            )
    results.sort(key=lambda r: r["score"], reverse=True)
    return results


def make_snippet(text: str, query_terms: list[str],
                 before: int = SNIPPET_BEFORE,
                 after: int = SNIPPET_AFTER) -> str:
    """One line of ``text`` around the first occurrence of any query term.

    The matched term is wrapped in [brackets] so it is easy to spot.
    If no term occurs, the first 120 characters are returned instead.
    """
    lowered = text.lower()
    first_pos = None
    first_term = None
    for term in query_terms:
        pos = lowered.find(term)
        if pos != -1 and (first_pos is None or pos < first_pos):
            first_pos, first_term = pos, term
    if first_pos is None:
        snippet = text[: before + after].replace("\n", " ").strip()
        return snippet + ("..." if len(text) > before + after else "")
    start = max(0, first_pos - before)
    end = min(len(text), first_pos + len(first_term) + after)
    snippet = text[start:end].replace("\n", " ")
    # Drop a leading Markdown heading marker ("# Docker" -> "Docker").
    snippet = re.sub(r"^#+\s*", "", snippet)
    # Highlight the matched term (case-insensitive, first occurrence only).
    pattern = re.compile(re.escape(first_term), re.IGNORECASE)
    snippet = pattern.sub(lambda m: f"[{m.group(0)}]", snippet, count=1)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(text) else ""
    return prefix + snippet.strip() + suffix


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def cmd_index(args) -> int:
    if not os.path.isdir(args.folder):
        print(f"error: folder not found: {args.folder}", file=sys.stderr)
        return 2
    index = build_index(args.folder)
    save_index(index, args.index_file)
    print(f"indexed {index['total_docs']} document(s) from {args.folder}")
    print(f"unique terms: {len(index['doc_freq'])}")
    print(f"index saved to {args.index_file}")
    return 0


def cmd_search(args) -> int:
    if not os.path.exists(args.index_file):
        print(f"error: index file not found: {args.index_file}\n"
              f"run: python docsearch.py index <folder> first",
              file=sys.stderr)
        return 2
    index = load_index(args.index_file)
    results = search(index, args.query)
    if not results:
        print(f'No results found for "{args.query}".')
        return 0
    print(f'{len(results)} result(s) for "{args.query}":\n')
    for rank, result in enumerate(results, start=1):
        with open(os.path.join(args.folder, result["doc"]),
                  encoding="utf-8") as f:
            text = f.read()
        snippet = make_snippet(text, tokenize(args.query))
        print(f"{rank}. {result['doc']}  (score {result['score']})")
        print(f"   {snippet}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="docsearch",
        description="Local document search engine with an inverted index.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_index = sub.add_parser("index", help="build an index from a folder")
    p_index.add_argument("folder", help="folder of .md/.txt files to index")
    p_index.add_argument("--index-file", default=DEFAULT_INDEX_FILE,
                         help=f"where to save the index "
                              f"(default: {DEFAULT_INDEX_FILE})")
    p_index.set_defaults(func=cmd_index)

    p_search = sub.add_parser("search", help="search the indexed documents")
    p_search.add_argument("query", help="search query, e.g. \"docker containers\"")
    p_search.add_argument("--index-file", default=DEFAULT_INDEX_FILE,
                          help=f"index file to read "
                               f"(default: {DEFAULT_INDEX_FILE})")
    p_search.add_argument("--folder", default="docs",
                          help="folder the indexed files live in, used to "
                               "read snippets (default: docs)")
    p_search.set_defaults(func=cmd_search)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
