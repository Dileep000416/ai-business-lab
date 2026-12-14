
import asyncio
import httpx

from bs4 import BeautifulSoup
from urllib.parse import urljoin


async def extract_article(url):
    """
    Download and extract structured content
    from a Brilliant Directories knowledge-base article.
    """

    headers = {
        "User-Agent": "KnowledgeBrainBot/1.0"
    }

    # Download the article HTML.
    async with httpx.AsyncClient(
        timeout=30,
        follow_redirects=True,
        headers=headers
    ) as client:

        response = await client.get(url)
        response.raise_for_status()

    # Parse the HTML.
    soup = BeautifulSoup(response.text, "html.parser")

    # Find the actual article container.
    article = soup.find("article", id="article-body")

    if article is None:
        raise ValueError(
            f"Article content not found: {url}"
        )

    # Extract the article title.
    title_element = article.find("h1")

    title = (
        title_element.get_text(" ", strip=True)
        if title_element
        else "Untitled Article"
    )

    # Extract headings before modifying the article.
    headings = [
        heading.get_text(" ", strip=True)
        for heading in article.find_all(
            ["h2", "h3", "h4"]
        )
    ]

    # Remove the article title and redundant article link.
    for element in article.find_all(
        "h1",
        class_="post-title"
    ):
        element.decompose()

    for element in article.select(".the-article-link"):
        element.decompose()

    # Remove unwanted HTML elements.
    for element in article.find_all(
        ["script", "style", "noscript"]
    ):
        element.decompose()

    # Extract readable content while preserving paragraphs.
    content_blocks = []

    for element in article.find_all(
        ["h2", "h3", "h4", "p", "li"]
    ):
        text = element.get_text(" ", strip=True)

        if text:
            content_blocks.append(text)

    content = "\n\n".join(content_blocks)

    # Extract screenshot and image references.
    images = []

    for image in article.find_all("img"):

        image_url = (
            image.get("src")
            or image.get("data-src")
        )

        if image_url:
            images.append({
                "url": urljoin(url, image_url),
                "alt": image.get("alt", "")
            })

    # Return structured article data.
    return {
        "title": title,
        "url": url,
        "content": content,
        "headings": headings,
        "images": images
    }


async def main():

    url = (
        "https://support.brilliantdirectories.com/"
        "support/solutions/articles/"
        "12000065940-guide-1-how-to-connect-a-live-domain-name"
    )

    article = await extract_article(url)

    print("\n--- ARTICLE TITLE ---")
    print(article["title"])

    print("\n--- ARTICLE URL ---")
    print(article["url"])

    print("\n--- HEADINGS ---")

    for heading in article["headings"]:
        print("-", heading)

    print("\n--- IMAGE REFERENCES ---")

    for image in article["images"]:
        print(image)

    print("\n--- CONTENT PREVIEW ---")
    print(article["content"][:2000])

    print("\n--- EXTRACTION SUMMARY ---")
    print("Characters:", len(article["content"]))
    print("Headings:", len(article["headings"]))
    print("Images:", len(article["images"]))


if __name__ == "__main__":
    asyncio.run(main())
 