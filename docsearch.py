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


