
import json
from pathlib import Path

from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent
TASK_DIR = BASE_DIR.parent
DATA_DIR = TASK_DIR / "data"

CHUNKS_FILE = DATA_DIR / "chunks.jsonl"
EMBEDDINGS_FILE = DATA_DIR / "embeddings.jsonl"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE = 16


def load_chunks():
    chunks = []

    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))

    return chunks


def main():
    if not CHUNKS_FILE.exists():
        print("Chunks file not found. Run chunking_service.py first.")
        return

    chunks = load_chunks()

    if not chunks:
        print("No chunks available for embedding.")
        return

    print("Loading embedding model:", MODEL_NAME)

    model = SentenceTransformer(MODEL_NAME)

    tokenizer = model.tokenizer
    max_tokens = model.max_seq_length

    print("Model maximum sequence length:", max_tokens)
    print("Total chunks:", len(chunks))

    # Validate token lengths before embedding.
    for index, chunk in enumerate(chunks):
        token_ids = tokenizer.encode(
            chunk["content"],
            add_special_tokens=True,
            truncation=False
        )

        if len(token_ids) > max_tokens:
            raise ValueError(
                f"Chunk {index} exceeds the model token limit. "
                f"Found {len(token_ids)} tokens; "
                f"maximum is {max_tokens}. "
                "Reduce the chunk size and regenerate chunks."
            )

    print("Token validation successful.")

    texts = [chunk["content"] for chunk in chunks]

    vectors = model.encode(
        texts,
        batch_size=BATCH_SIZE,
        show_progress_bar=True,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    with open(EMBEDDINGS_FILE, "w", encoding="utf-8") as file:
        for chunk, vector in zip(chunks, vectors):
            record = {
                **chunk,
                "embedding": vector.tolist()
            }

            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    print("\n--- EMBEDDING SUMMARY ---")
    print("Model:", MODEL_NAME)
    print("Chunks embedded:", len(vectors))
    print("Vector dimensions:", vectors.shape[1])
    print("Embedding file:", EMBEDDINGS_FILE)

    print("\nFirst vector preview:")
    print(vectors[0][:5])


if __name__ == "__main__":
    main()
