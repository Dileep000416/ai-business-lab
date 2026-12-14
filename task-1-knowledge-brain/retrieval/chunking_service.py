
import json
import re
import unicodedata
from pathlib import Path

from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parent
TASK_DIR = BASE_DIR.parent
DATA_DIR = TASK_DIR / "data"

ARTICLES_FILE = DATA_DIR / "articles.jsonl"
CHUNKS_FILE = DATA_DIR / "chunks.jsonl"

CHUNK_TOKEN_SIZE = 220
CHUNK_TOKEN_OVERLAP = 40

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def clean_text(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\u00a0", " ")
    text = text.replace("Â ", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def create_chunks(article, tokenizer):
    content = clean_text(article.get("content", ""))

    if not content:
        return []

    token_ids = tokenizer.encode(
        content,
        add_special_tokens=False
    )

    if not token_ids:
        return []

    chunks = []

    start = 0
    chunk_index = 0

    step = CHUNK_TOKEN_SIZE - CHUNK_TOKEN_OVERLAP

    while start < len(token_ids):
        end = min(start + CHUNK_TOKEN_SIZE, len(token_ids))

        token_slice = token_ids[start:end]

        chunk_text = tokenizer.decode(
            token_slice,
            skip_special_tokens=True
        ).strip()

        if chunk_text:
            chunks.append({
                "title": article.get("title", "Untitled Article"),
                "source_url": article.get("url", ""),
                "chunk_index": chunk_index,
                "content": chunk_text,
                "images": article.get("images", [])
            })

            chunk_index += 1

        if end == len(token_ids):
            break

        start += step

    total_chunks = len(chunks)

    for chunk in chunks:
        chunk["total_chunks"] = total_chunks

    return chunks


def load_articles():
    articles = []

    with open(ARTICLES_FILE, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                articles.append(json.loads(line))

    return articles


def save_chunks(chunks):
    with open(CHUNKS_FILE, "w", encoding="utf-8") as file:
        for chunk in chunks:
            file.write(
                json.dumps(chunk, ensure_ascii=False) + "\n"
            )

    print(f"Saved {len(chunks)} chunks to {CHUNKS_FILE}")


def validate_chunks(chunks, tokenizer, max_tokens):
    for index, chunk in enumerate(chunks):
        token_count = len(
            tokenizer(
                chunk["content"],
                add_special_tokens=True,
                truncation=False
            )["input_ids"]
        )

        if token_count > max_tokens:
            raise ValueError(
                f"Chunk {index} exceeds token limit: "
                f"{token_count}/{max_tokens}. "
                "Reduce CHUNK_TOKEN_SIZE and regenerate."
            )

    print(
        f"Token validation passed: "
        f"{len(chunks)} chunks are within {max_tokens} tokens."
    )


def main():
    if not ARTICLES_FILE.exists():
        raise FileNotFoundError(
            f"Articles file not found: {ARTICLES_FILE}"
        )

    articles = load_articles()

    print(f"Loaded {len(articles)} articles.")

    model = SentenceTransformer(MODEL_NAME)

    tokenizer = model.tokenizer
    max_tokens = model.max_seq_length

    print(f"Embedding model: {MODEL_NAME}")
    print(f"Chunk size: {CHUNK_TOKEN_SIZE} tokens")
    print(f"Overlap: {CHUNK_TOKEN_OVERLAP} tokens")
    print(f"Model maximum: {max_tokens} tokens")

    all_chunks = []

    for index, article in enumerate(articles, start=1):
        article_chunks = create_chunks(article, tokenizer)

        all_chunks.extend(article_chunks)

        print(
            f"Processed article {index}/{len(articles)}: "
            f"{len(article_chunks)} chunks"
        )

    # Validate everything before replacing the existing chunks file.
    validate_chunks(
        all_chunks,
        tokenizer,
        max_tokens
    )

    save_chunks(all_chunks)

    print("\nCHUNKING SUMMARY")
    print("----------------")
    print(f"Articles processed: {len(articles)}")
    print(f"Total chunks: {len(all_chunks)}")
    print(f"Chunk size: {CHUNK_TOKEN_SIZE} tokens")
    print(f"Overlap: {CHUNK_TOKEN_OVERLAP} tokens")
    print(f"Model maximum: {max_tokens} tokens")
    print(f"Output: {CHUNKS_FILE}")


if __name__ == "__main__":
    main()
