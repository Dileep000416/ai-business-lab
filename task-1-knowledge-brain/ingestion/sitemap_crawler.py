
import asyncio
import xml.etree.ElementTree as ET
import json

import httpx


SITEMAP_URL = (
    "https://support.brilliantdirectories.com/support/sitemap.xml"
)


def get_tag_name(element):
    """Return an XML tag name without its namespace."""
    return element.tag.rsplit("}", 1)[-1]


def get_child_text(element, tag_name):
    """Find a child element by its local tag name."""
    for child in element:
        if get_tag_name(child) == tag_name:
            return (child.text or "").strip()

    return ""


async def discover_article_urls(
    sitemap_url=SITEMAP_URL,
    delay_seconds=0.5
):
    """Discover article URLs from a sitemap or sitemap index."""

    article_urls = set()
    visited_sitemaps = set()

    async with httpx.AsyncClient(
        timeout=30.0,
        follow_redirects=True,
        headers={"User-Agent": "KnowledgeBrainBot/1.0"}
    ) as client:

        async def process_sitemap(url):
            if url in visited_sitemaps:
                return

            visited_sitemaps.add(url)

            if len(visited_sitemaps) > 1000:
                raise RuntimeError("Sitemap limit exceeded.")

            try:
                if len(visited_sitemaps) > 1:
                    await asyncio.sleep(delay_seconds)

                response = await client.get(url)
                response.raise_for_status()

                root = ET.fromstring(response.content)

            except (httpx.HTTPError, ET.ParseError) as error:
                raise RuntimeError(
                    f"Could not process sitemap: {url}"
                ) from error

            root_type = get_tag_name(root)

            if root_type == "sitemapindex":
                for sitemap in root:
                    if get_tag_name(sitemap) != "sitemap":
                        continue

                    child_url = get_child_text(sitemap, "loc")

                    if child_url:
                        await process_sitemap(child_url)

            elif root_type == "urlset":
                for page in root:
                    if get_tag_name(page) != "url":
                        continue

                    page_url = get_child_text(page, "loc")

                    if (
                        page_url.startswith(("http://", "https://"))
                        and "/support/solutions/articles/" in page_url
                    ):
                        article_urls.add(page_url)
            else:
                raise ValueError(
                    f"Unsupported sitemap format: {root_type}"
                )

        await process_sitemap(sitemap_url)

    return sorted(article_urls)



async def main():
    urls = await discover_article_urls()

    output_path = "task-1-knowledge-brain/article_urls.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            urls,
            file,
            indent=2,
            ensure_ascii=False
        )

    print(f"Total unique article URLs discovered: {len(urls)}")
    print(f"Article URLs saved to: {output_path}")

    for url in urls[:10]:
        print(url)


if __name__ == "__main__":
    asyncio.run(main())

