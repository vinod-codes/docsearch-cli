# docsearch-cli

A local document search engine (CLI) in pure Python — it builds an inverted index over a folder of `.md` / `.txt` files, then ranks matching documents with a TF-IDF-style score and shows a snippet with the query words in context.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) ![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB) ![Stdlib only](https://img.shields.io/badge/deps-stdlib%20only-brightgreen) ![Tests: 7 passing](https://img.shields.io/badge/tests-7%20passing-brightgreen)

```text
$ python3 docsearch.py search "docker"
2 result(s) for "docker":

1. docker.md  (score 27.709)
   [Docker]  Docker is a platform for building, shipping, and running applications in containers. A D...
2. kubernetes.md  (score 3.695)
   ...Pods are replaced.  Kubernetes is often used together with [Docker]: Docker builds the container image, and Kubernetes runs it. Learning Kubernetes means lea...

$ python3 docsearch.py search "zebra"
No results found for "zebra".
```

## What it is

Full-text search over a pile of notes is something every developer meets: searching internal docs, a knowledge base, or a folder of markdown notes. The naive approach — `grep` for each query — scans every file every time and gives no ranking: a document that mentions a term once looks the same as one that is *about* that term. An inverted index fixes both: it is built once (term → documents + counts), and a scoring function ranks the results so the most relevant document comes first. This project is that core in miniature — the same two ideas (inverted index + TF-IDF scoring) that power real search engines, without any external dependency.

## Quick start

Requires Python 3.10+ (developed and tested on Python 3.12.3). No dependencies to install. Six sample documents (Python, Docker, Kubernetes, Git, SQL, Linux — a few paragraphs each, written for this project) live in `docs/`, so the demo works out of the box.

```bash
python3 docsearch.py index docs/
python3 docsearch.py search "docker containers"
python3 docsearch.py search "kubernetes"
```

Options: `--index-file <path>` picks a different index file (default `index.json`); `search` also takes `--folder <path>` to say where the indexed files live for snippet reading (default `docs`).

## How it works

**Indexing** (`index <folder>`): walks the folder, tokenizes each file (lowercase words, punctuation dropped), and stores for every document its term counts, plus a document-frequency table (how many documents contain each term). The index is saved as JSON (`index.json` by default).

**Ranking** (`search "<query>"`): for each query term `t` in document `d`:

```text
score(d, t) = tf(d, t) × idf(t)
tf(d, t)    = how many times t appears in d
idf(t)      = log((N + 1) / (df(t) + 1)) + 1
```

`N` is the total number of documents, `df(t)` the number of documents containing `t`. A term that appears in many documents (like "the") gets a low idf and barely moves the score; a rare term counts for more.

**Snippets:** for each result, the first occurrence of a query term is shown with ~60 characters of context before it and ~90 after, with the matched term wrapped in `[brackets]`.

## Example session

Real output from a run on 3 Dec 2026 (Python 3.12.3), over the 6 sample documents in `docs/`:

```text
$ python3 docsearch.py index docs/
indexed 6 document(s) from docs/
unique terms: 446
index saved to index.json

$ python3 docsearch.py search "kubernetes containers"
2 result(s) for "kubernetes containers":

1. kubernetes.md  (score 25.862)
   [Kubernetes]  Kubernetes is an open-source system for orchestrating containers. When an application gr...
2. docker.md  (score 9.236)
   ...latform for building, shipping, and running applications in [containers]. A Docker container packages an application together with its libraries and settings, so...
```

Note how ranking behaves: "docker" ranks `docker.md` (27.709) far above `kubernetes.md` (3.695), which only mentions Docker in passing — the document that is *about* Docker wins. And "kubernetes containers" ranks `kubernetes.md` first even though `docker.md` also mentions containers, because the rare term (kubernetes) outweighs the common one.

## Tech stack

| Layer | Technology | Why |
| ----- | ---------- | --- |
| Index | `dict` term → documents + counts | The inverted index, the core data structure of search |
| Scoring | TF-IDF-style (`math.log`) | Rare terms count more; frequent mentions count more |
| Persistence | `json` | The index is a plain JSON file |
| CLI | `argparse` | `index` / `search` subcommands |
| Tests | `unittest` (stdlib) | Temp directories, no fixtures on disk |

## Project structure

```text
docsearch-cli/
├── docsearch.py        # tokenizer, index builder, scoring, snippets, CLI
├── docs/               # 6 sample documents (linux, sql, git, kubernetes, python, docker)
├── index.json          # generated sample index (built by `index docs/`)
└── test_docsearch.py   # 7 tests
```

## Testing

```bash
python3 -m unittest test_docsearch -v
```

7 tests, all passing (verified 3 Dec 2026, `Ran 7 tests in 0.003s — OK`): indexing finds terms in the right documents; ranking is genuinely score-based (a document mentioning "docker" 6 times ranks above one mentioning it once); a rare term beats a common one; a query with no matches returns an empty result; snippets contain the query words, highlighted in brackets; and an end-to-end check that searching the bundled sample docs for "docker" ranks `docker.md` first.

## Limits

- Tokenization is lowercase words only — no stemming, no phrase search, no typo tolerance.
- Ranking is TF × IDF, not BM25 — good enough for a small doc set, not tuned for large corpora.
- Snippets show the first match with a fixed context window; they do not pick the "best" passage.
- Runs locally only — it is not deployed anywhere.

## Contributing

A personal project by Vinod Guruswamy. Issues and suggestions are welcome.

## License

MIT — see [LICENSE](LICENSE).
