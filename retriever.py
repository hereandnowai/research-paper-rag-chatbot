"""retriever.py: hybrid search (meaning + keywords), fused and re-ranked, filtered by role."""
import re  # pick the words out of a question
from fastembed.rerank.cross_encoder import TextCrossEncoder  # light re-ranker, runs on CPU
from langchain_core.documents import Document  # LangChain's text + metadata
import config, db  # our settings and database

store = db.vector_store()  # the chunks and their vectors
reranker = TextCrossEncoder(config.RERANKER, cache_dir=".models")  # downloaded once, then reused


def vector_search(question, level):  # search by meaning
    return store.similarity_search(question, k=config.SEARCH_K, filter={"min_role": {"$lte": level}})  # role filter


def keyword_search(question, level):  # search by exact words
    words = " or ".join(re.findall(r"\w+", question))  # any of the words may match
    rows = db.sql(f"""SELECT content, paper, title, page, min_role FROM {config.TABLE}
                      WHERE min_role <= %s AND to_tsvector('english', content) @@ websearch_to_tsquery('english', %s)
                      ORDER BY ts_rank_cd(to_tsvector('english', content), websearch_to_tsquery('english', %s)) DESC
                      LIMIT %s""", (level, words, words, config.SEARCH_K))  # same role filter, in SQL
    return [Document(c, metadata={"paper": p, "title": t, "page": n, "min_role": r}) for c, p, t, n, r in rows]  # as Documents


def fuse(*rankings, k=60):  # Reciprocal Rank Fusion
    scores, docs = {}, {}  # score and document per chunk
    for ranking in rankings:  # each search result list
        for rank, doc in enumerate(ranking, start=1):  # best is rank 1
            scores[doc.page_content] = scores.get(doc.page_content, 0) + 1 / (k + rank)  # add 1/(k+rank)
            docs[doc.page_content] = doc  # remember the chunk
    return [docs[text] for text in sorted(scores, key=scores.get, reverse=True)][:config.SEARCH_K]  # best first


def rerank(question, docs):  # read question and chunk together
    scores = reranker.rerank(question, [d.page_content for d in docs])  # one score per chunk
    ranked = sorted(zip(scores, docs), key=lambda pair: pair[0], reverse=True)  # highest first
    return [(round(float(s), 2), d) for s, d in ranked[:config.FINAL_K]]  # the best few


def retrieve(question, role):  # the whole retrieval step
    level = config.ROLES[role]  # what this user may read
    fused = fuse(vector_search(question, level), keyword_search(question, level))  # two searches, one list
    return rerank(question, fused) if fused else []  # the best few


def locked(question, role):  # is the best answer on a shelf this role may not read?
    level, top = config.ROLES[role], max(config.ROLES.values())  # this user, and everything
    if level == top:  # admins can read every paper
        return False  # nothing is locked
    best = retrieve(question, "admin")[:1]  # the best passage in the whole library
    return bool(best) and best[0][0] > 0.5 and best[0][1].metadata["min_role"] > level  # a real match, on a locked shelf
