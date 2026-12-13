"""eval.py: does retrieval find the right passage? Compare the four ways of searching."""
import re  # find the answer inside a chunk
import config, retriever  # settings and search

GOLDEN = [  # question, paper, text that the right chunk must contain
    ("How many attention heads does the Transformer use?", "attention", r"h = 8"),
    ("What value of warmup_steps did the Transformer use?", "attention", r"warmup_steps = 4000"),
    ("What BLEU score did the Transformer reach for English to German?", "attention", r"28\.4"),
    ("How was the Transformer protected from overfitting?", "attention", r"dropout"),
    ("How long does word2vec take to learn good word vectors?", "word2vec", r"less than a day"),
    ("In word2vec, what is King minus Man plus Woman?", "word2vec", r"King"),
    ("What score did MeMo reach on NarrativeQA?", "memo", r"53\.58"),
    ("How does MeMo avoid forgetting old knowledge?", "memo", r"catastrophic forgetting"),
    ("How much did Engram improve the MMLU score?", "engram", r"MMLU"),
    ("How does Engram look up its stored memory?", "engram", r"hash"),
    ("What is context rot?", "rlm", r"context rot"),
    ("Where does a recursive language model keep the long prompt?", "rlm", r"REPL"),
]  # add your own questions here


def position(docs, paper, pattern):  # 1 for first place, 0 if missing
    for rank, doc in enumerate(docs[:config.FINAL_K], start=1):  # only what reaches the model
        if doc.metadata["paper"] == paper and re.search(pattern, doc.page_content):  # right chunk
            return rank  # found it
    return 0  # not found


def methods(question, level=1):  # the four ways to search
    meaning = retriever.vector_search(question, level)  # embeddings only
    words = retriever.keyword_search(question, level)  # keywords only
    hybrid = retriever.fuse(meaning, words)  # both, fused
    reranked = [doc for _, doc in retriever.rerank(question, hybrid)]  # plus re-ranker
    return {"vector": meaning, "keyword": words, "hybrid": hybrid, "hybrid + rerank": reranked}  # all four


ranks = {}  # method -> list of positions
for question, paper, pattern in GOLDEN:  # every test question
    for name, docs in methods(question).items():  # every method
        ranks.setdefault(name, []).append(position(docs, paper, pattern))  # record the rank
print(f"{len(GOLDEN)} questions, top {config.FINAL_K} chunks, embedding: {config.EMBEDDING}")  # header
for name, found in ranks.items():  # one line per method
    hit = sum(r > 0 for r in found) / len(found)  # share of questions found
    mrr = sum(1 / r for r in found if r) / len(found)  # rewards a higher place
    print(f"{name:16} hit@{config.FINAL_K} {hit:.2f}   MRR {mrr:.2f}")  # result
