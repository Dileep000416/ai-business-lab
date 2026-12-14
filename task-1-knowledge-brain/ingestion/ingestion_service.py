
import asyncio
import json
from pathlib import Path

from article_extractor import extract_article


# File paths
BASE_DIR = Path(__file__).resolve().parent

URLS_FILE = BASE_DIR / "article_urls.json"
ARTICLES_FILE = BASE_DIR / "articles.jsonl"
CHECKPOINT_FILE = BASE_DIR / "processed_urls.json"
FAILED_FILE = BASE_DIR / "failed_urls.json"


# Ingestion configuration
BATCH_LIMIT = 5
MAX_CONCURRENT_REQUESTS = 3
MAX_RETRIES = 3
REQUEST_DELAY = 0.5


def load_json_file(file_path, default):
    """Load JSON data or return a default value."""

    if not file_path.exists():
        return default

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json_file(file_path, data):
    """Save JSON data to a file."""

    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False
        )


async def ingest_articles():
    """Extract articles asynchronously with checkpoints."""

    # Load article URLs.
    urls = load_json_file(URLS_FILE, [])

    if not urls:
        print("No article URLs found.")
        return

    # Load previously processed URLs.
    processed_urls = set(
        load_json_file(CHECKPOINT_FILE, [])
    )

    # Load previously failed URLs.
    failed_urls = load_json_file(FAILED_FILE, [])

    # Select URLs that have not been processed successfully.
    pending_urls = [
        url for url in urls
        if url not in processed_urls
    ]

    if not pending_urls:
        print("All articles have already been processed.")
        return

    # Process only a small batch for the initial test.
    batch_urls = pending_urls[:BATCH_LIMIT]

    semaphore = asyncio.Semaphore(
        MAX_CONCURRENT_REQUESTS
    )

    file_lock = asyncio.Lock()

    print(f"Total URLs: {len(urls)}")
    print(f"Already processed: {len(processed_urls)}")
    print(f"Pending URLs: {len(pending_urls)}")
    print(f"Current batch: {len(batch_urls)}")

    async def process_single_article(url):
        """Extract one article with retry handling."""

        async with semaphore:

            for attempt in range(1, MAX_RETRIES + 1):

                try:
                    article = await extract_article(url)

                    # Save article and checkpoint safely.
                    async with file_lock:

                        with open(
                            ARTICLES_FILE,
                            "a",
                            encoding="utf-8"
                        ) as file:

                            file.write(
                                json.dumps(
                                    article,
                                    ensure_ascii=False
                                ) + "\n"
                            )

                        processed_urls.add(url)

                        save_json_file(
                            CHECKPOINT_FILE,
                            sorted(processed_urls)
                        )

                        # Remove this URL from failures
                        # if a previous attempt had failed.
                        failed_urls[:] = [
                            item for item in failed_urls
                            if item["url"] != url
                        ]

                        save_json_file(
                            FAILED_FILE,
                            failed_urls
                        )

                    print(f"SUCCESS: {article['title']}")

                    await asyncio.sleep(REQUEST_DELAY)

                    return True

                except Exception as error:

                    print(
                        f"Attempt {attempt} failed for {url}"
                    )

                    print(f"Error: {error}")

                    if attempt < MAX_RETRIES:
                        await asyncio.sleep(attempt)

                    else:

                        async with file_lock:

                            failed_urls.append({
                                "url": url,
                                "error": str(error)
                            })

                            save_json_file(
                                FAILED_FILE,
                                failed_urls
                            )

                        print(f"FAILED: {url}")

                        return False

    # Process the batch concurrently.
    results = await asyncio.gather(
        *[
            process_single_article(url)
            for url in batch_urls
        ]
    )

    successful_count = sum(results)
    failed_count = len(results) - successful_count

    print("\n--- INGESTION SUMMARY ---")
    print("Batch size:", len(batch_urls))
    print("Successful:", successful_count)
    print("Failed:", failed_count)
    print("Total processed:", len(processed_urls))
    print("Remaining:", len(urls) - len(processed_urls))


async def main():
    await ingest_articles()


if __name__ == "__main__":
    asyncio.run(main())
