
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent
TASK_DIR = BASE_DIR.parent
DATA_DIR = TASK_DIR / "data"

VECTOR_DB_DIR = DATA_DIR / "chroma_db"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME = "brilliant_directories_knowledge"

TOP_K = 5


def load_collection():
    """Connect to the persistent ChromaDB collection."""

    client = chromadb.PersistentClient(
        path=str(VECTOR_DB_DIR)
    )

    collection = client.get_collection(
        name=COLLECTION_NAME
    )

    return collection


def search_knowledge(query, model, collection, top_k=TOP_K):
    """Find relevant knowledge chunks for a user question."""

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if collection.count() == 0:
        return []

    # Convert the user's question into an embedding.
    query_embedding = model.encode(
        query,
        normalize_embeddings=True
    ).tolist()

    # Search ChromaDB using cosine distance.
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved_results = []

    for index, document in enumerate(results["documents"][0]):
        metadata = results["metadatas"][0][index]
        distance = results["distances"][0][index]

        retrieved_results.append({
            "content": document,
            "title": metadata["title"],
            "source_url": metadata["source_url"],
            "chunk_index": metadata["chunk_index"],
            "distance": distance
        })

    return retrieved_results


def main():
    print("Loading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    collection = load_collection()

    print("Connected to ChromaDB.")
    print("Knowledge records:", collection.count())

    query = input("\nEnter your question: ").strip()

    results = search_knowledge(
        query=query,
        model=model,
        collection=collection
    )

    if not results:
        print("No knowledge records found.")
        return

    print("\n--- RETRIEVAL RESULTS ---")

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("Title:", result["title"])
        print("Chunk:", result["chunk_index"])
        print("Cosine distance:", round(result["distance"], 4))
        print("Content:", result["content"])
        print("Source:", result["source_url"])


if __name__ == "__main__":
    main()
