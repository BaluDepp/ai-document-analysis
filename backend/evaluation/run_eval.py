"""Retrieval evaluation for StudyLens.

Measures how often the search finds the passage that contains the answer, for different
chunk sizes and embedding backends. It uses the SAME cleaning, chunking and embedding code as the app.

Run from the backend folder (venv active):
    python evaluation/run_eval.py

Metrics (a chunk counts as correct when it contains the answer phrase from questions.json):
    Hit@k  share of questions where a correct chunk is among the top k results
    MRR    mean reciprocal rank: 1 / rank of the first correct chunk (0 if not found)

Writes evaluation/results.md and evaluation/results.csv.
"""
import csv
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from documents.services.chunking import split_into_chunks  # noqa: E402
from documents.services.cleaning import clean_text  # noqa: E402
from documents.services.embeddings import embed  # noqa: E402

CHUNK_SIZES = [500, 1000, 1500]
OVERLAP = 150
KS = (1, 3, 6)


def norm(s):
    return re.sub(r"\s+", " ", s.lower()).strip()


def available_backends():
    backends = ["hash"]
    try:
        import fastembed  # noqa: F401
        embed(["test"], "fastembed")          # make sure the model can really load
        backends.append("fastembed")
    except Exception as e:
        print(f"[info] neural embeddings (fastembed) not available, testing hash only: {type(e).__name__}")
    return backends


def evaluate(text, questions, size, backend):
    chunks = split_into_chunks(text, size, OVERLAP)
    chunk_norm = [norm(c) for c in chunks]
    mat = np.array(embed(chunks, backend), dtype=np.float32)
    mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-9
    qvecs = np.array(embed([q["question"] for q in questions], backend), dtype=np.float32)
    qvecs /= np.linalg.norm(qvecs, axis=1, keepdims=True) + 1e-9

    hits = {k: 0 for k in KS}
    rr_sum, missing = 0.0, 0
    for q, qv in zip(questions, qvecs):
        phrase = norm(q["answer_contains"])
        relevant = {i for i, c in enumerate(chunk_norm) if phrase in c}
        if not relevant:
            missing += 1            # phrase got split across chunks: cannot be scored for this setting
            continue
        order = np.argsort(-(mat @ qv))
        rank = next(r for r, idx in enumerate(order, 1) if idx in relevant)
        rr_sum += 1 / rank
        for k in KS:
            hits[k] += rank <= k
    n = len(questions) - missing
    return {"backend": backend, "chunk_size": size, "chunks": len(chunks), "questions": n,
            **{f"hit@{k}": hits[k] / n for k in KS}, "mrr": rr_sum / n}


def main():
    text = clean_text((HERE / "sample_doc.txt").read_text(encoding="utf-8"))
    questions = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    rows = [evaluate(text, questions, size, b) for b in available_backends() for size in CHUNK_SIZES]

    head = "| Embeddings | Chunk size | Chunks | Questions | Hit@1 | Hit@3 | Hit@6 | MRR |\n|---|---|---|---|---|---|---|---|\n"
    body = "".join(f"| {r['backend']} | {r['chunk_size']} | {r['chunks']} | {r['questions']} | "
                   f"{r['hit@1']:.0%} | {r['hit@3']:.0%} | {r['hit@6']:.0%} | {r['mrr']:.2f} |\n" for r in rows)
    (HERE / "results.md").write_text(head + body, encoding="utf-8")
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(head + body)
    print("Saved evaluation/results.md and evaluation/results.csv")


if __name__ == "__main__":
    main()
