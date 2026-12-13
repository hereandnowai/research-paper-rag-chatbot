"""app.py: the web server. Run: uv run uvicorn app:app --port 8000"""
import json  # send data as JSON lines
from uuid import UUID  # chat ids must look like ids
from fastapi import FastAPI, Header, HTTPException  # the web framework
from fastapi.responses import FileResponse, StreamingResponse  # page and live answer
from langchain_core.messages import AIMessage, HumanMessage  # chat messages
from pydantic import BaseModel  # check request bodies
import auth, guardrails, memory, rag  # our modules

app = FastAPI(title="Caramel AI research-paper chatbot")  # the server


class Login(BaseModel):  # what /login expects
    username: str  # who
    password: str  # secret


class Question(BaseModel):  # what /chat expects
    question: str  # the message
    conversation_id: UUID | None = None  # empty for a new chat


def require_user(authorization):  # every private route calls this
    user = auth.current_user(authorization.removeprefix("Bearer "))  # read the token
    if not user:  # missing, fake or expired
        raise HTTPException(401, "Please sign in again.")  # refuse
    return user  # (username, role)


@app.get("/")  # the chat page
def home():  # one HTML file
    return FileResponse("static/index.html")  # serve it


@app.post("/login")  # sign in
def login(body: Login):  # name and password
    token = auth.login(body.username, body.password)  # check them
    if not token:  # wrong
        raise HTTPException(401, "Wrong name or password.")  # refuse
    return {"token": token, "role": auth.USERS[body.username][1]}  # the pass


@app.get("/conversations")  # your chat list
def conversations(authorization: str = Header("")):  # needs a token
    username, _ = require_user(authorization)  # who is asking
    return memory.list_conversations(username)  # only theirs


@app.get("/conversations/{cid}")  # open an old chat
def conversation(cid: UUID, authorization: str = Header("")):  # needs a token
    username, _ = require_user(authorization)  # who is asking
    cid = str(cid)  # back to text
    if not memory.owns(username, cid):  # someone else's chat
        raise HTTPException(404, "Not found.")  # don't even say it exists
    return [{"role": m.type, "content": m.content, "sources": m.additional_kwargs.get("sources", [])}  # one message
            for m in memory.messages(cid)]  # in order


@app.post("/chat")  # ask a question
def chat(body: Question, authorization: str = Header("")):  # needs a token
    username, role = require_user(authorization)  # who is asking
    if reason := guardrails.check_question(body.question):  # input guardrail
        raise HTTPException(400, reason)  # refuse
    cid = str(body.conversation_id or memory.new_conversation(username, body.question))  # new or old chat
    if not memory.owns(username, cid):  # not yours
        raise HTTPException(404, "Not found.")  # refuse
    sources, stream = rag.answer(body.question, role, memory.messages(cid))  # retrieve and generate

    def reply():  # send the answer piece by piece
        yield json.dumps({"conversation_id": cid, "sources": sources}) + "\n"  # citations first
        text = ""  # the full answer
        for piece in stream:  # each new word
            text += piece  # keep it
            yield json.dumps({"token": piece}) + "\n"  # send it
        memory.save(cid, [HumanMessage(body.question), AIMessage(text, additional_kwargs={"sources": sources})])  # persist

    return StreamingResponse(reply(), media_type="application/x-ndjson")  # live response
