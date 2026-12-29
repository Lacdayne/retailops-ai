"""Re-rank only already authorized, effective documents. Corpus is capped at 50."""

import math
import re
from collections import Counter


def tokens(value):
    words = re.findall(r"[\w]+", value.casefold())
    return words + [" ".join(pair) for pair in zip(words, words[1:], strict=False)]


def bm25(query, rows):
    corpus = [
        Counter(
            tokens(d["text"]) + tokens(d["text"].splitlines()[0]) * 2 + tokens(d["document_id"])
        )
        for d in rows
    ]
    average = sum(c.total() for c in corpus) / max(1, len(corpus))
    terms = set(tokens(query))
    freq = Counter(t for c in corpus for t in c)

    def score(c):
        return sum(
            math.log(1 + (len(rows) - freq[t] + 0.5) / (freq[t] + 0.5))
            * c[t]
            * 2.2
            / (c[t] + 1.2 * (0.25 + 0.75 * c.total() / average))
            for t in sorted(terms)
            if t in c
        )

    return sorted(
        [dict(row, bm25=round(score(c), 6)) for row, c in zip(rows, corpus, strict=True)],
        key=lambda r: -r["bm25"],
    )


def hybrid(query, dense):
    lexical = bm25(query, dense)
    ranks = {d["chunk_id"]: i for i, d in enumerate(dense, 1)}
    for i, d in enumerate(lexical, 1):
        d["rrf"] = 1 / (60 + ranks[d["chunk_id"]]) + (2.25 / (60 + i) if d["bm25"] else 0)
    return sorted(lexical, key=lambda d: -d["rrf"])
