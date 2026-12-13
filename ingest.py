"""ingest.py: PDF -> text -> chunks -> vectors -> Postgres. Run once, and again when papers change."""
import json, time, urllib.request  # standard library
from pathlib import Path  # file paths
from langchain_core.documents import Document  # LangChain's text + metadata
from langchain_text_splitters import RecursiveCharacterTextSplitter  # recursive chunking
from langchain_postgres.v2.indexes import HNSWIndex  # fast approximate search
from pypdf import PdfReader  # reads PDF files
import config, db  # our settings and database

DATA = Path("data")  # where PDFs and notes live
PAPERS = json.loads(Path("papers.json").read_text())  # which papers, and who may read them


def download(paper):  # fetch one PDF from arXiv
    path = DATA / f"{paper['key']}.pdf"  # local file name
    if not path.exists():  # download only once
        request = urllib.request.Request(f"https://arxiv.org/pdf/{paper['arxiv']}",  # official arXiv link
                                         headers={"User-Agent": "research-paper-rag-chatbot/1.0"})  # say who we are
        data = urllib.request.urlopen(request, timeout=60).read()  # download
        if not data.startswith(b"%PDF"):  # an error page is not a paper
            raise SystemExit(f"arXiv did not return a PDF for {paper['arxiv']}; try again later")  # stop
        path.write_bytes(data)  # save it
        time.sleep(3)  # be polite to arXiv
    return path  # the PDF on disk


def load():  # one Document per page
    pages = []  # collect them here
    for paper in PAPERS:  # every paper
        for number, page in enumerate(PdfReader(download(paper)).pages, start=1):  # every page
            text = (page.extract_text() or "").replace("-\n", "").replace("\x00", "")  # join split words
            pages.append(Document(text, metadata={"paper": paper["key"], "title": paper["title"],  # who said it
                                  "page": number, "min_role": config.ROLES[paper["min_role"]]}))  # who may read it
    notes = (DATA / "team-notes.md").read_text()  # a private note, admins only
    pages.append(Document(notes, metadata={"paper": "team-notes", "title": "HERE AND NOW AI team notes (sample)",  # label
                          "page": 1, "min_role": config.ROLES["admin"]}))  # admin only
    return pages  # ready to split


def split(pages):  # recursive chunking
    splitter = RecursiveCharacterTextSplitter(chunk_size=config.CHUNK_SIZE,  # size limit
                                              chunk_overlap=config.CHUNK_OVERLAP,  # shared edge
                                              separators=["\n\n", "\n", ". ", " ", ""],  # try big breaks first
                                              keep_separator="end")  # the full stop stays with its sentence
    chunks = splitter.split_documents(pages)  # metadata is copied to every chunk
    if config.ADD_TITLE:  # a chunk alone doesn't say which paper it came from
        for chunk in chunks:  # so for every chunk
            chunk.page_content = f"{chunk.metadata['title']}\n{chunk.page_content}"  # add the title on top
    return chunks  # ready to embed


def main():  # run the whole pipeline
    chunks = split(load())  # load, then chunk
    size = config.EMBEDDINGS[config.EMBEDDING]["size"]  # numbers per vector
    db.sql("CREATE EXTENSION IF NOT EXISTS vector")  # switch on pgvector
    db.engine.init_vectorstore_table(table_name=config.TABLE, vector_size=size, overwrite_existing=True,  # fresh table
                                     metadata_columns=[db.Column("paper", "TEXT"), db.Column("title", "TEXT"),  # filters
                                                       db.Column("page", "INTEGER"), db.Column("min_role", "INTEGER")])  # role
    store = db.vector_store()  # open the table
    started = time.time()  # time the embedding
    for i in range(0, len(chunks), 32):  # in small batches
        store.add_documents(chunks[i:i + 32])  # embed these chunks and save them
    store.apply_vector_index(HNSWIndex(name=f"{config.TABLE}_hnsw"))  # build the search index
    print(f"{len(PAPERS)} papers + 1 note -> {len(chunks)} chunks in {time.time() - started:.0f} s ({config.EMBEDDING})")  # report


if __name__ == "__main__":  # run as a script
    main()  # start
