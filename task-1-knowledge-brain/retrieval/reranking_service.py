
from sentence_transformers import CrossEncoder

from hybrid_retrieval_service import (
    load_collection,
    search_hybrid
)
from bm25_service import load_chunks, create_bm25_index
from sentence_transformers import SentenceTransformer


EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANKING_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

CANDIDATE_K = 10
FINAL_TOP_K = 5


def rerank_results(query, results, reranker, top_k=FINAL_TOP_K):
    """
    Rerank retrieved chunks using query-document relevance scores.
    """

    if not query.strip() or not results:
        return []

    pairs = [
    (
        query,
        f"Title: {result['title']}\nContent: {result['content']}"
    )
    for result in results
]

    scores = reranker.predict(
        pairs,
        batch_size=16,
        show_progress_bar=False
    )

    reranked_results = []

    for result, score in zip(results, scores):
        reranked_results.append({
            **result,
            "cross_encoder_score": float(score)
        })

    reranked_results.sort(
        key=lambda item: item["cross_encoder_score"],
        reverse=True
    )

    return reranked_results[:top_k]


def main():
    print("Loading embedding model...")

    embedding_model = SentenceTransformer(
        EMBEDDING_MODEL
    )

    print("Loading cross-encoder model...")

    reranker = CrossEncoder(
        RERANKING_MODEL,
        max_length=512
    )

    collection = load_collection()

    chunks = load_chunks()
    bm25_index = create_bm25_index(chunks)

    print("Connected to retrieval services.")
    print("ChromaDB records:", collection.count())
    print("BM25 chunks:", len(chunks))

    query = input("\nEnter your question: ").strip()

    if not query:
        print("Please enter a question.")
        return

    hybrid_results = search_hybrid(
        query=query,
        model=embedding_model,
        collection=collection,
        chunks=chunks,
        bm25_index=bm25_index
    )

    print("\n--- HYBRID RETRIEVAL RESULTS ---")

    if not hybrid_results:
        print("No relevant results found.")
        return

    for rank, result in enumerate(hybrid_results, start=1):
        print(
            f"{rank}. {result['title']} "
            f"(RRF: {result['rrf_score']:.6f})"
        )

    reranked_results = rerank_results(
        query=query,
        results=hybrid_results,
        reranker=reranker,
        top_k=FINAL_TOP_K
    )

    print("\n--- CROSS-ENCODER RERANKED RESULTS ---")

    for rank, result in enumerate(reranked_results, start=1):
        print(f"\nResult {rank}")
        print("Title:", result["title"])
        print("Chunk:", result["chunk_index"])
        print(
            "Cross-encoder score:",
            round(result["cross_encoder_score"], 4)
        )
        print("Content:", result["content"])
        print("Source:", result["source_url"])


if __name__ == "__main__":
    main()
