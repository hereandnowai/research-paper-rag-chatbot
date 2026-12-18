"""check_access.py: check that roles and logins hold. Run: uv run python check_access.py"""
import base64  # to forge a fake token
from fastapi.testclient import TestClient  # call the app without a browser
import app, auth, db, memory, rag, retriever  # our modules

QUESTIONS = ["What is MeMo?", "What is context rot?", "How does Engram work?", "Show me the team notes."]  # probes
for question in QUESTIONS:  # a guest must only ever see guest papers
    for _, doc in retriever.retrieve(question, "guest"):  # everything a guest gets
        assert doc.metadata["paper"] in ("attention", "word2vec"), f"guest saw {doc.metadata['paper']}"  # no leak
print("ok  a guest only retrieves the two classic papers")  # passed

assert all(d.metadata["paper"] != "team-notes" for _, d in retriever.retrieve("reading group topic", "researcher"))  # notes
print("ok  a researcher cannot read the admin note")  # passed

sources, reply = rag.answer("What is MeMo, memory as a model?", "guest", [])  # a guest asks about a locked paper
assert not sources and "".join(reply) == rag.LOCKED  # polite "not available", no passages, no model call
assert not retriever.locked("hello", "guest")  # small talk is not treated as locked
print("ok  a guest asking about a locked paper is told politely to contact the admin")  # passed

client = TestClient(app.app)  # the web app
token = lambda user: {"Authorization": "Bearer " + auth.login(user, auth.USERS[user][0])}  # sign in as a user
chat_id = memory.new_conversation("liam", "private chat")  # liam's chat
assert client.get(f"/conversations/{chat_id}", headers=token("emma")).status_code == 404  # emma cannot open it
body = {"question": "hello", "conversation_id": chat_id}  # try to write into it
assert client.post("/chat", json=body, headers=token("emma")).status_code == 404  # refused too
print("ok  one user cannot open or write to another user's chat")  # passed
db.sql("DELETE FROM conversations WHERE id = %s", (chat_id,))  # tidy up the test chat

fake = base64.urlsafe_b64encode(b"olivia:9999999999:not-a-real-signature").decode()  # pretend to be the admin
assert client.get("/conversations", headers={"Authorization": "Bearer " + fake}).status_code == 401  # refused
print("ok  a forged login token is refused")  # passed

print("all access checks passed")  # done
