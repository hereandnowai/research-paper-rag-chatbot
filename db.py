"""db.py: one place to connect to Postgres and the vector store."""
import psycopg  # the Postgres driver
from langchain_postgres import Column, PGEngine, PGVectorStore  # LangChain + pgvector
import config  # our settings
import providers  # our models

engine = PGEngine.from_connection_string(config.DATABASE_URL.replace("postgresql://", "postgresql+psycopg://"))  # pool


def sql(query, params=None):  # run one SQL statement
    with psycopg.connect(config.DATABASE_URL, autocommit=True) as conn:  # open a connection
        cur = conn.execute(query, params)  # run it
        return cur.fetchall() if cur.description else []  # rows, if it returns any


def vector_store():  # our table of chunks and their vectors
    return PGVectorStore.create_sync(engine, table_name=config.TABLE, embedding_service=providers.embeddings(),  # where and how
                                     metadata_columns=["paper", "title", "page", "min_role"])  # filterable columns
