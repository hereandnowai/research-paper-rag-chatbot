"""demo.py: the same question without and with retrieval, then a follow-up. Run: uv run python demo.py"""
import config, providers, rag  # settings, models and the RAG steps
from langchain_core.messages import AIMessage, HumanMessage  # chat messages

QUESTION = "What is MeMo, Memory as a Model, a 2026 research paper? Answer in two or three sentences."  # one question
FOLLOW_UP = "What did it score on NarrativeQA?"  # "it" needs the chat to make sense

print(f"chat model: {config.CHAT_MODELS[config.CHAT_PROVIDER]}")  # which model is answering
print(f"\nQUESTION: {QUESTION}")  # asked twice
print("\n--- WITHOUT retrieval ---")  # the model on its own
print(providers.chat_model().invoke(QUESTION).content)  # nothing added

print("\n--- WITH retrieval ---")  # the same model, plus RAG
sources, stream = rag.answer(QUESTION, "researcher", [])  # search, then answer
first = "".join(stream)  # the whole answer
print(first)  # show it
for s in sources:  # where it came from
    print(f"   [{s['n']}] {s['title']}, page {s['page']}")  # citation

history = [HumanMessage(QUESTION), AIMessage(first)]  # the chat so far
print(f"\nFOLLOW-UP: {FOLLOW_UP}")  # the short question
print(f"REWRITTEN: {rag.standalone(FOLLOW_UP, history)}")  # what we actually search for
sources, stream = rag.answer(FOLLOW_UP, "researcher", history)  # search and answer
print("".join(stream))  # the answer
for s in sources:  # where it came from
    print(f"   [{s['n']}] {s['title']}, page {s['page']}")  # citation
