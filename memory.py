"""memory.py: chats stay in Postgres, so they are still there when you come back."""
import uuid  # unique conversation ids
import psycopg  # the Postgres driver
from langchain_postgres import PostgresChatMessageHistory  # LangChain's chat history table
import config, db  # our settings and database

db.sql("""CREATE TABLE IF NOT EXISTS conversations (id uuid PRIMARY KEY, username text NOT NULL,
          title text NOT NULL, created_at timestamptz DEFAULT now())""")  # who owns which chat
with psycopg.connect(config.DATABASE_URL) as conn:  # open a connection
    PostgresChatMessageHistory.create_tables(conn, "chat_history")  # the messages table


def new_conversation(username, title):  # start a chat
    cid = str(uuid.uuid4())  # a new id
    db.sql("INSERT INTO conversations (id, username, title) VALUES (%s, %s, %s)", (cid, username, title[:60]))  # save
    return cid  # give it back


def list_conversations(username):  # only your own chats
    rows = db.sql("SELECT id, title FROM conversations WHERE username = %s ORDER BY created_at DESC", (username,))  # newest
    return [{"id": str(i), "title": t} for i, t in rows]  # as JSON


def owns(username, cid):  # is this your chat?
    return bool(db.sql("SELECT 1 FROM conversations WHERE id = %s AND username = %s", (cid, username)))  # check


def messages(cid):  # read one chat
    with psycopg.connect(config.DATABASE_URL) as conn:  # open a connection
        return PostgresChatMessageHistory("chat_history", cid, sync_connection=conn).messages  # all messages


def save(cid, new_messages):  # write to one chat
    with psycopg.connect(config.DATABASE_URL) as conn:  # open a connection
        PostgresChatMessageHistory("chat_history", cid, sync_connection=conn).add_messages(new_messages)  # append
