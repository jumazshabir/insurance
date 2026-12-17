import hashlib
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

from docx import Document
from langchain_core.documents import Document as LCDocument
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings
from pypdf import PdfReader


BASE_DIR = Path(__file__).resolve().parent
CHROMA_DIR = BASE_DIR / "chroma_db"
PDF_DIR = BASE_DIR / "pdfs"
DEFAULT_DOC = BASE_DIR / "AI_Chatbot_Knowledge_Dataset.docx"

EMBEDDING_MODEL = "nomic-embed-text"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")


def ollama_status() -> tuple[bool, list[str], str]:
    try:
        with urllib.request.urlopen(f"{OLLAMA_URL}/api/tags", timeout=3) as response:
            payload = json.loads(response.read().decode("utf-8"))
        models = [
            item.get("name", "")
            for item in payload.get("models", [])
            if item.get("name")
        ]
        return True, models, "Connected"
    except Exception as exc:
        return False, [], f"Ollama unavailable: {exc}"


def embedding_model_status() -> bool:
    _, models, _ = ollama_status()
    return any(name.split(":")[0] == EMBEDDING_MODEL for name in models)


def extract_pdf(path: Path) -> list[tuple[str, int]]:
    pages = []
    reader = PdfReader(str(path))
    for number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append((text, number))
    return pages


def extract_docx(path: Path) -> list[tuple[str, int]]:
    document = Document(str(path))
    lines = []
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            lines.append(paragraph.text.strip())
    for table in document.tables:
        for row in table.rows:
            lines.append(" | ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
    return [("\n".join(lines), 1)] if lines else []


def extract_document(path: Path) -> tuple[list[tuple[str, int]], int]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf(path), len(PdfReader(str(path)).pages)
    if suffix == ".docx":
        pages = extract_docx(path)
        return pages, 1
    raise ValueError(f"Unsupported file type: {suffix}")


def _file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def get_vector_store() -> Chroma:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    embeddings = OllamaEmbeddings(model=EMBEDDING_MODEL, base_url=OLLAMA_URL)
    return Chroma(
        collection_name="insurance_knowledge",
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR),
    )


def ingested_document_ids(vector_store: Chroma) -> set[str]:
    try:
        result = vector_store._collection.get(include=["metadatas"])
        digests = {
            metadata.get("document_digest")
            for metadata in result.get("metadatas", [])
            if isinstance(metadata, dict) and metadata.get("document_digest")
        }
        return digests
    except Exception:
        return set()


def process_documents(paths: list[Path], progress_callback=None) -> dict:
    started = time.time()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=150,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    vector_store = get_vector_store()
    existing_ids = ingested_document_ids(vector_store)
    total_chunks = 0
    completed_batches = 0
    pages_processed = 0
    skipped = []
    errors = []

    for index, path in enumerate(paths, start=1):
        try:
            if progress_callback:
                progress_callback(index - 1, len(paths), "Reading documents", f"Reading {path.name}")
            digest = _file_digest(path)
            document_id = f"{digest}"

            if any(existing_id.startswith(document_id) for existing_id in existing_ids):
                skipped.append(path.name)
                continue

            if progress_callback:
                progress_callback(index - 1, len(paths), "Extracting text", f"Extracting {path.name}")
            page_data, page_count = extract_document(path)
            pages_processed += page_count

            if progress_callback:
                progress_callback(index - 1, len(paths), "Splitting text into chunks", f"Chunking {path.name}")

            documents = []
            for text, page_number in page_data:
                chunks = splitter.split_text(text)
                for chunk_index, chunk in enumerate(chunks):
                    chunk_id = hashlib.sha256(
                        f"{document_id}:{page_number}:{chunk_index}:{chunk}".encode("utf-8")
                    ).hexdigest()
                    documents.append(LCDocument(
                        page_content=chunk,
                        id=chunk_id,
                        metadata={
                            "filename": path.name,
                            "page": page_number,
                            "document_digest": document_id,
                            "chunk": chunk_index,
                        },
                    ))

            if progress_callback:
                progress_callback(index - 1, len(paths), "Generating embeddings", f"Embedding {len(documents)} chunks")

            if documents:
                for batch_start in range(0, len(documents), 20):
                    batch = documents[batch_start:batch_start + 20]
                    vector_store.add_documents(batch, ids=[document.id for document in batch])
                    completed_batches += 1
                    total_chunks += len(batch)

            if progress_callback:
                progress_callback(index, len(paths), "Saving embeddings in ChromaDB", f"Saved {path.name}")

        except Exception as exc:
            errors.append(f"{path.name}: {exc}")

    return {
        "total_chunks": total_chunks,
        "pages_processed": pages_processed,
        "completed_batches": completed_batches,
        "processing_time": time.time() - started,
        "skipped": skipped,
        "errors": errors,
        "success": not errors,
    }

