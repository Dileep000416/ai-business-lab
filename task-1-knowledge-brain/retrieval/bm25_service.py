
import json
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

BASE_DIR = Path(__file__).resolve().parent
TASK_DIR = BASE_DIR.parent
DATA_DIR = TASK_DIR / "data"

CHUNKS_FILE = DATA_DIR / "chunks.jsonl"

TOP_K = 5


def tokenize(text):
    """Convert text into lowercase searchable tokens."""
    return re.findall(r"\b[a-z0-9]+\b", text.lower())


def load_chunks():
    """Load article chunks from the JSONL file."""
    chunks = []

    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))

    return chunks


def create_bm25_index(chunks):
    """Build a BM25 index using the article chunk content."""

    tokenized_documents = [
        tokenize(chunk["content"])
        for chunk in chunks
    ]

    return BM25Okapi(tokenized_documents)


def search_bm25(query, chunks, bm25_index, top_k=TOP_K):
    """Retrieve the most relevant chunks using keyword matching."""

    query_tokens = tokenize(query)

    if not query_tokens:
        raise ValueError("Search query must contain searchable words.")

    scores = bm25_index.get_scores(query_tokens)

    ranked_indices = sorted(
        range(len(scores)),
        key=lambda index: scores[index],
        reverse=True
    )

    results = []

    for index in ranked_indices[:top_k]:
        if scores[index] <= 0:
            continue

        chunk = chunks[index]

        results.append({
            "title": chunk["title"],
            "source_url": chunk["source_url"],
            "chunk_index": chunk["chunk_index"],
            "content": chunk["content"],
            "bm25_score": float(scores[index])
        })

    return results


def main():
    if not CHUNKS_FILE.exists():
        print("Chunks file not found. Run chunking_service.py first.")
        return

    chunks = load_chunks()

    if not chunks:
        print("No chunks available.")
        return

    print("Loaded chunks:", len(chunks))

    bm25_index = create_bm25_index(chunks)

    print("BM25 index created successfully.")

    query = input("\nEnter your question: ").strip()

    results = search_bm25(
        query=query,
        chunks=chunks,
        bm25_index=bm25_index
    )

    print("\n--- BM25 SEARCH RESULTS ---")

    if not results:
        print("No matching keyword results found.")
        return

    for rank, result in enumerate(results, start=1):
        print(f"\nResult {rank}")
        print("Title:", result["title"])
        print("Chunk:", result["chunk_index"])
        print("BM25 score:", round(result["bm25_score"], 4))
        print("Content:", result["content"])
        print("Source:", result["source_url"])


if __name__ == "__main__":
    main()
