
import hashlib
import json
from pathlib import Path

import chromadb


BASE_DIR = Path(__file__).resolve().parent
TASK_DIR = BASE_DIR.parent
DATA_DIR = TASK_DIR / "data"

EMBEDDINGS_FILE = DATA_DIR / "embeddings.jsonl"
VECTOR_DB_DIR = DATA_DIR / "chroma_db"

COLLECTION_NAME = "brilliant_directories_knowledge"
EXPECTED_DIMENSIONS = 384
BATCH_SIZE = 100


def load_embeddings():
    records = []

    with open(EMBEDDINGS_FILE, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def create_chunk_id(record):
    """Generate a stable ID for each article chunk."""
    unique_value = (
        f"{record['source_url']}::{record['chunk_index']}"
    )

    return hashlib.sha256(
        unique_value.encode("utf-8")
    ).hexdigest()


def main():
    if not EMBEDDINGS_FILE.exists():
        print("Embeddings file not found. Run embedding_service.py first.")
        return

    records = load_embeddings()

    if not records:
        print("No embeddings available.")
        return

    client = chromadb.PersistentClient(
        path=str(VECTOR_DB_DIR)
    )

    # Remove the old collection to eliminate stale sample records.
    existing_collections = client.list_collections()

    existing_names = [
        collection.name
        for collection in existing_collections
    ]

    if COLLECTION_NAME in existing_names:
        client.delete_collection(name=COLLECTION_NAME)
        print("Deleted existing collection.")

    # Create a clean collection.
    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )

    print("Created a fresh collection.")
    print("Collection:", COLLECTION_NAME)

    # Validate that every embedding has a unique ID.
    all_ids = [
        create_chunk_id(record)
        for record in records
    ]

    if len(all_ids) != len(set(all_ids)):
        raise ValueError(
            "Duplicate chunk IDs detected in embeddings."
        )

    print("Unique chunk ID validation passed.")

    # Store embeddings in batches.
    for start in range(0, len(records), BATCH_SIZE):
        batch = records[start:start + BATCH_SIZE]

        ids = []
        embeddings = []
        documents = []
        metadatas = []

        for record in batch:
            vector = record.get("embedding", [])

            if len(vector) != EXPECTED_DIMENSIONS:
                raise ValueError(
                    f"Invalid embedding dimensions for "
                    f"{record.get('title', 'Unknown article')}: "
                    f"expected {EXPECTED_DIMENSIONS}, "
                    f"got {len(vector)}"
                )

            ids.append(create_chunk_id(record))
            embeddings.append(vector)
            documents.append(record["content"])

            metadatas.append({
                "title": record.get("title", "Untitled Article"),
                "source_url": record.get("source_url", ""),
                "chunk_index": record.get("chunk_index", 0),
                "total_chunks": record.get("total_chunks", 0)
            })

        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )

        print(
            f"Stored batch: {start + 1} - "
            f"{start + len(batch)}"
        )

    # Verify the final collection count.
    final_count = collection.count()

    print("\n--- VECTOR STORAGE SUMMARY ---")
    print("Records processed:", len(records))
    print("Records in collection:", final_count)
    print("Vector dimensions:", EXPECTED_DIMENSIONS)
    print("Database location:", VECTOR_DB_DIR)

    if final_count != len(records):
        raise ValueError(
            f"Collection count mismatch: expected "
            f"{len(records)}, got {final_count}"
        )

    print("\nSUCCESS: Full vector database verified.")


if __name__ == "__main__":
    main()
