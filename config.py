"""config.py: the single source of truth. Change a provider or a setting here."""
import os  # read settings from the environment (the .env file)
import secrets  # makes a random signing key
from dotenv import load_dotenv  # loads the .env file

load_dotenv()  # API keys live in .env, never in the code

CHAT_PROVIDER = os.getenv("CHAT_PROVIDER", "ollama")  # "ollama", "openai" or "gemini"
EMBEDDING = os.getenv("EMBEDDING", "embeddinggemma")  # pick any key from EMBEDDINGS below

CHAT_MODELS = {  # the model that writes the answer
    "ollama": "qwen3.5:4b",  # free, runs on your own computer
    "openai": os.getenv("OPENAI_MODEL", "gpt-6-luna"),  # needs OPENAI_API_KEY (paid)
    "gemini": os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),  # needs GOOGLE_API_KEY
}  # one entry per chat provider

EMBEDDINGS = {  # each embedding model has its own size, prompts and table
    "embeddinggemma": {"provider": "ollama", "model": "embeddinggemma", "size": 768,  # small, open-weight
                       "query": "task: search result | query: ", "doc": "title: none | text: "},  # its prompts
    "nomic": {"provider": "ollama", "model": "nomic-embed-text", "size": 768,  # open source
              "query": "search_query: ", "doc": "search_document: "},  # its prompts
    "openai": {"provider": "openai", "model": "text-embedding-3-small", "size": 1536,  # paid API
               "query": "", "doc": ""},  # no prompts needed
    "gemini": {"provider": "gemini", "model": "gemini-embedding-2", "size": 768,  # Google API
               "query": "", "doc": ""},  # no prompts needed
}  # add your own model here

RERANKER = "jinaai/jina-reranker-v1-tiny-en"  # tiny model (about 130 MB) that re-orders results
CHUNK_SIZE = 1200  # characters per chunk (about 300 tokens)
CHUNK_OVERLAP = 150  # characters shared by neighbouring chunks
ADD_TITLE = os.getenv("ADD_TITLE", "1") == "1"  # put the paper's title on top of every chunk
SEARCH_K = 10  # candidates from each search
FINAL_K = 4  # chunks that reach the model

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://rag:rag@localhost:5440/rag")  # Postgres + pgvector
TABLE = f"chunks_{EMBEDDING}" + ("" if ADD_TITLE else "_notitle")  # one table per setup, so they never mix
ROLES = {"guest": 0, "researcher": 1, "admin": 2}  # higher number, more access
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)  # signs logins; random at every start unless set in .env
