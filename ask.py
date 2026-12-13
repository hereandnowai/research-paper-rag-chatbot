"""ask.py: ask one question from the terminal. Run: uv run python ask.py researcher "What is MeMo?" """
import sys  # read the command line
import rag  # the RAG steps

role, question = sys.argv[1], sys.argv[2]  # who is asking, and what
sources, stream = rag.answer(question, role, [])  # search, then answer
print("".join(stream))  # the answer
for s in sources:  # every passage the model was given
    print(f"   [{s['n']}] {s['title']}, page {s['page']}")  # citation
