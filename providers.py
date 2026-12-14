"""providers.py: turns the settings in config.py into LangChain model objects."""
from langchain_core.embeddings import Embeddings  # LangChain's embedding interface
import config  # our settings


def chat_model():  # the model that writes answers
    name = config.CHAT_MODELS[config.CHAT_PROVIDER]  # which model to load
    if config.CHAT_PROVIDER == "ollama":  # local and free
        from langchain_ollama import ChatOllama  # Ollama connector
        return ChatOllama(model=name, temperature=0, reasoning=False, num_ctx=8192)  # thinking off
    if config.CHAT_PROVIDER == "openai":  # OpenAI's API
        from langchain_openai import ChatOpenAI  # OpenAI connector
        return ChatOpenAI(model=name)  # reads OPENAI_API_KEY
    from langchain_google_genai import ChatGoogleGenerativeAI  # Google connector
    return ChatGoogleGenerativeAI(model=name)  # reads GOOGLE_API_KEY


class Prefixed(Embeddings):  # adds the prompts each embedding model expects
    def __init__(self, inner, spec):  # wrap a real embedding model
        self.inner, self.spec = inner, spec  # keep both

    def embed_documents(self, texts):  # used while indexing
        return self.inner.embed_documents([self.spec["doc"] + t for t in texts])  # add doc prompt

    def embed_query(self, text):  # used for every question
        return self.inner.embed_query(self.spec["query"] + text)  # add query prompt


def embeddings():  # the model that turns text into numbers
    spec = config.EMBEDDINGS[config.EMBEDDING]  # the chosen model
    if spec["provider"] == "ollama":  # local and free
        from langchain_ollama import OllamaEmbeddings  # Ollama connector
        inner = OllamaEmbeddings(model=spec["model"], dimensions=spec["size"])  # runs on your machine, vectors of this size
    elif spec["provider"] == "openai":  # OpenAI's API
        from langchain_openai import OpenAIEmbeddings  # OpenAI connector
        inner = OpenAIEmbeddings(model=spec["model"])  # reads OPENAI_API_KEY
    else:  # Google's API
        from langchain_google_genai import GoogleGenerativeAIEmbeddings  # Google connector
        inner = GoogleGenerativeAIEmbeddings(model=spec["model"], output_dimensionality=spec["size"])  # 768 numbers
    return Prefixed(inner, spec)  # same prompts on both sides
