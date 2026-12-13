"""chunk_demo.py: the same text, cut five ways. Run it and compare."""
import re  # split sentences
from langchain_text_splitters import CharacterTextSplitter, RecursiveCharacterTextSplitter, TokenTextSplitter  # splitters

TEXT = ("RAG has two halves. First we index the papers once.\n\n"  # paragraph one
        "Then, for every question, we search them. The best passages go to the model.")  # paragraph two


def sentences(text, size):  # group whole sentences up to the size
    chunks, current = [], ""  # finished chunks and the one being filled
    for sentence in re.split(r"(?<=[.!?])\s+", text):  # cut after . ! ?
        if current and len(current) + len(sentence) + 1 > size:  # it would not fit
            chunks.append(current)  # close this chunk
            current = ""  # start a new one
        current = f"{current} {sentence}".strip()  # add the sentence
    return chunks + [current]  # include the last one


DEMOS = {  # name -> the chunks it makes
    "1. fixed size": CharacterTextSplitter(separator="", chunk_size=60, chunk_overlap=0).split_text(TEXT),  # every 60 letters
    "2. fixed + overlap": CharacterTextSplitter(separator="", chunk_size=60, chunk_overlap=15).split_text(TEXT),  # shared edges
    "3. sentences": sentences(TEXT, 60),  # never cuts a sentence
    "4. recursive": RecursiveCharacterTextSplitter(chunk_size=60, chunk_overlap=0, separators=["\n\n", "\n", ". ", " ", ""], keep_separator="end").split_text(TEXT),  # paragraph, line, sentence, word
    "5. tokens": TokenTextSplitter(chunk_size=16, chunk_overlap=0).split_text(TEXT),  # counts model tokens
}  # also worth knowing: splitting by headings, and "semantic" splitting where the meaning changes

for name, chunks in DEMOS.items():  # print every result
    print(f"\n{name}: {len(chunks)} chunks")  # how many
    for chunk in chunks:  # each chunk
        print(f"   |{chunk}|".replace("\n", "⏎"))  # show its exact edges
