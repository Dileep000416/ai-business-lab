
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from retrieval_service import search_knowledge
from bm25_service import load_chunks, create_bm25_index, search_bm25

BASE_DIR = Path(__file__).resolve().parent
TASK_DIR = BASE_DIR.parent
DATA_DIR = TASK_DIR / "data"

VECTOR_DB_DIR = DATA_DIR / "chroma_db"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "brilliant_directories_knowledge"

CANDIDATE_K = 10
FINAL_TOP_K = 5
RRF_CONSTANT = 60


def load_collection():
    client = chromadb.PersistentClient(
        path=str(VECTOR_DB_DIR)
    )

    return client.get_collection(
        name=COLLECTION_NAME
    )


def get_document_id(result):
    """Identify the same chunk across both retrieval systems."""

    return (
        f"{result['source_url']}::"
        f"{result['chunk_index']}"
    )


def reciprocal_rank_fusion(semantic_results, keyword_results):
    """Combine semantic and BM25 rankings using RRF."""

    fused_results = {}

    retrieval_lists = [
        ("semantic_rank", semantic_results),
        ("bm25_rank", keyword_results)
    ]

    for rank_name, results in retrieval_lists:
        for rank, result in enumerate(results, start=1):

            document_id = get_document_id(result)

            if document_id not in fused_results:
                fused_results[document_id] = {
                    **result,
                    "rrf_score": 0.0,
                    "semantic_rank": None,
                    "bm25_rank": None
                }

            fused_results[document_id]["rrf_score"] += (
                1 / (RRF_CONSTANT + rank)
            )

            fused_results[document_id][rank_name] = rank

    ranked_results = sorted(
        fused_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    return ranked_results[:FINAL_TOP_K]


def search_hybrid(query, model, collection, chunks, bm25_index):
    """Retrieve and fuse results from semantic and keyword search."""

    semantic_results = search_knowledge(
        query=query,
        model=model,
        collection=collection,
        top_k=CANDIDATE_K
    )

    keyword_results = search_bm25(
        query=query,
        chunks=chunks,
        bm25_index=bm25_index,
        top_k=CANDIDATE_K
    )

    return reciprocal_rank_fusion(
        semantic_results,
        keyword_results
    )


def main():
    print("Loading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    collection = load_collection()
    chunks = load_chunks()
    bm25_index = create_bm25_index(chunks)

    print("Connected to ChromaDB.")
    print("ChromaDB records:", collection.count())
    print("BM25 chunks:", len(chunks))

    query = input("\nEnter your question: ").strip()

    results = search_hybrid(
        query=query,
        model=model,
        collection=collection,
        chunks=chunks,
        bm25_index=bm25_index
    )

    print("\n--- HYBRID RETRIEVAL RESULTS ---")

    if not results:
        print("No relevant results found.")
        return

    for rank, result in enumerate(results, start=1):
        print(f"\nResult {rank}")
        print("Title:", result["title"])
        print("Chunk:", result["chunk_index"])
        print("RRF score:", round(result["rrf_score"], 6))
        print("Semantic rank:", result["semantic_rank"])
        print("BM25 rank:", result["bm25_rank"])
        print("Content:", result["content"])
        print("Source:", result["source_url"])


if __name__ == "__main__":
    main()
