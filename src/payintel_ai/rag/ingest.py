"""Ingestion: load the knowledge base, chunk it, embed it, and build both indexes.

Run:  uv run python -m payintel_ai.rag.ingest

Indexing-time flow (runs once, and again whenever documents change):

  data/kb/*.md -> split by headings -> split long sections -> chunks with metadata
     -> chunks.json (used by BM25 keyword search)
     -> embeddings -> Chroma vector store with an HNSW index (used by semantic search)
"""

import json
import shutil
from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

KB_DIR = "data/kb"
INDEX_DIR = "data/index"
CHUNKS_PATH = f"{INDEX_DIR}/chunks.json"
CHROMA_DIR = f"{INDEX_DIR}/chroma"
COLLECTION = "payintel_kb"

CHUNK_SIZE = 800     # characters, about 150-200 tokens: one focused topic per chunk
CHUNK_OVERLAP = 100  # repeat a little text at chunk edges so a sentence isn't cut off from its context


def load_documents(kb_dir: str = KB_DIR) -> list[Document]:
    """Read every markdown file in the knowledge base, remembering which file it came from."""
    docs = []
    for path in sorted(Path(kb_dir).glob("*.md")):
        docs.append(Document(page_content=path.read_text(encoding="utf-8"), metadata={"source": path.name}))
    return docs


def chunk_documents(docs: list[Document]) -> list[Document]:
    """Split documents into chunks.

    Step 1 splits on markdown headings, so a chunk never mixes two topics
    (e.g. two different error codes). Step 2 splits any section that is still
    too long, with a small overlap. Each chunk keeps its source file and section
    title as metadata, which we need for citations and evaluation.
    """
    by_heading = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "title"), ("##", "section")], strip_headers=False
    )
    by_size = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)

    chunks = []
    for doc in docs:
        for part in by_heading.split_text(doc.page_content):
            for piece in by_size.split_text(part.page_content):
                metadata = {
                    "source": doc.metadata["source"],
                    "title": part.metadata.get("title", ""),
                    "section": part.metadata.get("section", part.metadata.get("title", "")),
                }
                chunks.append(Document(page_content=piece, metadata=metadata))

    for i, chunk in enumerate(chunks):
        chunk.metadata["chunk_id"] = f"c{i:03d}"
    return chunks


def save_chunks(chunks: list[Document], path: str = CHUNKS_PATH) -> None:
    """Save chunk text + metadata. BM25 is rebuilt from this file at query time (it's fast)."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    rows = [{"text": c.page_content, **c.metadata} for c in chunks]
    Path(path).write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")


def load_chunks(path: str = CHUNKS_PATH) -> list[Document]:
    """Read chunks back from chunks.json."""
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Document(page_content=row.pop("text"), metadata=row) for row in rows]


def build_vector_store(chunks: list[Document], embeddings, persist_dir: str = CHROMA_DIR):
    """Embed every chunk and store it in Chroma (which builds an HNSW index).

    We start from an empty folder each time, so the index always matches chunks.json.
    The chunk_id is used as the vector's ID, so BM25 and vector results can be fused by ID.
    """
    from langchain_chroma import Chroma

    shutil.rmtree(persist_dir, ignore_errors=True)
    return Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        ids=[c.metadata["chunk_id"] for c in chunks],
        collection_name=COLLECTION,
        persist_directory=persist_dir,
        collection_metadata={"hnsw:space": "cosine"},  # cosine similarity, as the embedding model expects
    )


def main() -> None:
    from payintel_ai.llm import get_embeddings

    docs = load_documents()
    chunks = chunk_documents(docs)
    save_chunks(chunks)
    print(f"Loaded {len(docs)} documents -> {len(chunks)} chunks (saved to {CHUNKS_PATH})")

    build_vector_store(chunks, get_embeddings())
    print(f"Embedded {len(chunks)} chunks into Chroma at {CHROMA_DIR}")

    for source in sorted({c.metadata["source"] for c in chunks}):
        n = sum(c.metadata["source"] == source for c in chunks)
        print(f"  {source:<45} {n} chunks")


if __name__ == "__main__":
    main()
