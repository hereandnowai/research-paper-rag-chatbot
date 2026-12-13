# Caramel AI: a RAG chatbot for research papers

A small, complete retrieval-augmented generation (RAG) app by **[HERE AND NOW AI](https://hereandnowai.com)**.
Ask about AI research papers, including ones published after your language model was trained, and get answers with
page citations. Everything runs on your own computer with free models.

**What is inside:** recursive chunking · EmbeddingGemma · PostgreSQL + pgvector · hybrid search (meaning + keywords,
Reciprocal Rank Fusion) · a small re-ranker · role-based access control · chat history in Postgres · LangChain.

## The papers

Downloaded from arXiv by `ingest.py` (the PDFs are not copied into this repository):

| Paper | arXiv | Who can read it |
|---|---|---|
| Attention Is All You Need | 1706.03762 | guest and above |
| Efficient Estimation of Word Representations in Vector Space | 1301.3781 | guest and above |
| MeMo: Memory as a Model | 2605.15156 | researcher and above |
| Recursive Language Models | 2512.24601 | researcher and above |
| Conditional Memory via Scalable Lookup (Engram) | 2601.07372 | researcher and above |

The roles are only a demonstration: these papers are public. `data/team-notes.md` is made-up sample data that only
an admin can read.

## Run it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), [Ollama](https://ollama.com/download),
[Docker Desktop](https://www.docker.com/products/docker-desktop/) (free for personal use and small businesses) and
[Git](https://git-scm.com/downloads). About 5 GB of free disk space covers the models.

```sh
git clone https://github.com/hereandnowai/research-paper-rag-chatbot
cd research-paper-rag-chatbot
ollama pull qwen3.5:4b          # the model that writes answers
ollama pull embeddinggemma      # the model that turns text into vectors
cp .env.example .env            # Windows PowerShell: copy .env.example .env
docker compose up -d            # PostgreSQL with pgvector on port 5440
uv sync                         # install the Python packages
uv run python ingest.py         # download, chunk, embed and store the papers
uv run uvicorn app:app --port 8000
```

Open <http://127.0.0.1:8000>.

| Demo user | Password | Sees |
|---|---|---|
| `emma` | `guest123` | the two classic papers |
| `liam` | `research123` | all five papers |
| `olivia` | `admin123` | all five papers and the team note |

These are demo accounts written in the code. Use a real identity provider for anything real.

Logins are signed with `SECRET_KEY`. Leave it unset and a random key is made at every start, so you sign in again after
a restart. To stay signed in, put your own long random value in `.env`:
`python3 -c "import secrets; print(secrets.token_hex(32))"`.

## Change the models

`config.py` is the single source of truth. Set these in `.env`, then run `ingest.py` again after changing the
embedding model (each model gets its own table):

```sh
CHAT_PROVIDER=ollama      # ollama | openai | gemini
EMBEDDING=embeddinggemma  # embeddinggemma | nomic | openai | gemini
```

`embeddinggemma` and `nomic` (run `ollama pull nomic-embed-text` first) were tested. The `openai` and `gemini`
switches were only checked without calling the services, so treat them as untested. They need your own API key;
OpenAI is paid.

## Try the other pieces

```sh
uv run python chunk_demo.py   # the same text cut five ways
uv run python eval.py         # measure retrieval: vector, keyword, hybrid, hybrid + re-rank
uv run python check_access.py # check the role and login rules
uv run python demo.py         # one question without and with retrieval, then a follow-up
uv run python ask.py researcher "What is context rot?"
```

## What it can get wrong

PDF text extraction flattens tables. In our test, the chatbot read a number from the wrong column of a results table.
Check figures against the cited page before you quote them, or improve the parsing step.

At this size PostgreSQL may scan every chunk and skip the HNSW index. With a much larger library and a role filter,
check that restricted roles still get enough results (pgvector's iterative index scans help).

## Build it yourself

[PROMPTS.md](PROMPTS.md) has step-by-step prompts for any AI coding assistant.

## Licenses

Code: MIT. The papers belong to their authors. The models have their own terms, including the
[Gemma terms](https://ai.google.dev/gemma/terms) for EmbeddingGemma.
