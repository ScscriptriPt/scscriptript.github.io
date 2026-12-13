#!/usr/bin/env python3
"""Download the two OpenAI Agent articles, including code and local images.

Install with ``python -m pip install -r scripts/requirements-agent-articles.txt``.
Run from any directory. The default output is drafts/openai-agents-sources/.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, unquote, urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup, Tag


SOURCES = (
    (
        "practical-guide",
        "https://openai.com/business/guides-and-resources/"
        "a-practical-guide-to-building-ai-agents/",
        None,
    ),
    (
        "building-agents",
        "https://developers.openai.com/tracks/building-agents",
        "https://developers.openai.com/tracks/building-agents.md",
    ),
)
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept": "*/*"}
STYLE = """
body { max-width: 75ch; margin: 2rem auto; padding: 0 1rem; line-height: 1.65; }
img, video { max-width: 100%; height: auto; }
pre { overflow-x: auto; padding: 1rem; background: #f4f4f4; }
table { border-collapse: collapse; display: block; overflow-x: auto; }
th, td { border: 1px solid #aaa; padding: .4rem .6rem; }
"""


def fetch(url: str) -> tuple[bytes, str, str]:
    """Use normal TLS verification and retry transient transport failures."""
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers=HEADERS), timeout=25) as response:
                return response.read(), response.geturl(), response.headers.get_content_type()
        except HTTPError as error:
            if error.code not in (408, 429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(attempt + 1)
    raise RuntimeError(f"Could not fetch {url}")


def write_file(path: Path, data: bytes) -> dict:
    """Replace only a named output file, leaving other files alone."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(data)
    temporary.replace(path)
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def extract_article(page: BeautifulSoup, kind: str) -> Tag:
    article = BeautifulSoup("<article></article>", "html.parser").article
    title = page.find("h1")
    if title is None:
        raise ValueError("The downloaded page has no article title")

    if kind == "practical-guide":
        body = page.select_one("[data-toc-content]")
        if body is None or not body.find("h2", string="Conclusion"):
            raise ValueError("The practical guide body or conclusion could not be found")
        article.append(copy.deepcopy(title))
        for child in body.children:
            heading = child.find("h2") if isinstance(child, Tag) else None
            if heading and heading.get_text(" ", strip=True) == "Interested in bringing AI to your business?":
                break
            article.append(copy.deepcopy(child))
        return article

    body = page.select_one("article#mainContent")
    header = title.find_parent("header")
    if body is None or header is None or body.find(id="conclusion-and-next-steps") is None:
        raise ValueError("The learning track body, header, or conclusion could not be found")
    article.append(copy.deepcopy(header))
    # The page supplies different cover images on mobile and desktop.
    mobile = page.select_one('main img[src$="/agents-card.png"]')
    desktop = page.select_one('main img[src$="/agents-banner.png"]')
    if mobile is None or desktop is None:
        raise ValueError("The learning track covers could not be found")
    picture = page.new_tag("picture")
    source = page.new_tag("source", media="(min-width: 48rem)")
    source["srcset"] = desktop["src"]
    picture.append(source)
    picture.append(copy.deepcopy(mobile))
    article.append(picture)
    for child in body.children:
        article.append(copy.deepcopy(child))
    return article


def code_text(pre: Tag) -> str:
    """Read the actual code lines without the website's line-number column."""
    rows = pre.find_all("div", recursive=False)
    if not rows:
        return pre.get_text()
    lines = []
    for row in rows:
        parts = row.find_all(recursive=False)
        if len(parts) != 2 or parts[0].name != "span" or parts[1].name != "div":
            raise ValueError("The website code-line structure changed")
        if parts[0].get_text().strip() != str(len(lines) + 1):
            raise ValueError("The website code line numbers are not sequential")
        lines.append(parts[1].get_text())
    return "\n".join(lines)


def normalize_article(article: Tag) -> list[str]:
    code_blocks = []
    for pre in list(article.find_all("pre")):
        text = code_text(pre)
        code_blocks.append(text)
        replacement = BeautifulSoup("<pre><code></code></pre>", "html.parser").pre
        replacement.code.string = text
        wrapper = pre.parent if pre.parent.name == "code" else pre
        wrapper.replace_with(replacement)

    for element in list(article.select("script, style, button, nav, aside, svg, noscript")):
        element.decompose()
    for element in article.find_all(True):
        for attribute in list(element.attrs):
            if attribute in ("class", "style", "hidden") or attribute.startswith(("on", "data-")):
                del element[attribute]
    return code_blocks


def image_url(url: str, base_url: str) -> str:
    absolute = urljoin(base_url, url)
    parsed = urlsplit(absolute)
    if parsed.hostname == "images.ctfassets.net":
        # Download the original asset once instead of every responsive transform.
        query = [(key, value) for key, value in parse_qsl(parsed.query)
                 if key not in ("w", "h", "q", "fm", "fit", "f")]
        return urlunsplit(parsed._replace(query=urlencode(query), fragment=""))
    return urlunsplit(parsed._replace(fragment=""))


def srcset_entries(value: str) -> list[tuple[str, str]]:
    entries = []
    for candidate in value.split(","):
        parts = candidate.strip().split(maxsplit=1)
        if parts:
            entries.append((parts[0], parts[1] if len(parts) > 1 else ""))
    return entries


def download_images(article: Tag, base_url: str, output: Path) -> list[dict]:
    originals: dict[str, list[str]] = {}
    for element in article.select("img, picture source"):
        candidates = []
        if element.get("src"):
            candidates.append(element["src"])
        candidates.extend(url for url, _ in srcset_entries(element.get("srcset", "")))
        for url in candidates:
            original = image_url(url, base_url)
            aliases = originals.setdefault(original, [])
            if url not in aliases:
                aliases.append(url)

    def download(item: tuple[int, tuple[str, list[str]]]) -> dict:
        number, (url, aliases) = item
        result = {"source_url": url, "page_urls": aliases}
        try:
            data, final_url, content_type = fetch(url)
            if not content_type.startswith("image/"):
                raise ValueError(f"Expected an image, received {content_type}")
            basename = unquote(Path(urlsplit(final_url).path).name)
            basename = re.sub(r"[^A-Za-z0-9._-]", "-", basename)[:100] or "image"
            filename = f"images/{number:02d}-{basename}"
            result.update({"local_path": filename, "final_url": final_url,
                           "content_type": content_type, "status": "ok"})
            result.update(write_file(output / filename, data))
        except (OSError, ValueError) as error:
            result.update({"status": "failed", "error": str(error)})
        return result

    with ThreadPoolExecutor(max_workers=4) as pool:
        downloads = list(pool.map(download, enumerate(originals.items(), 1)))
    paths = {item["source_url"]: item["local_path"] for item in downloads
             if item["status"] == "ok"}

    for element in article.select("img, picture source"):
        if element.get("src"):
            url = image_url(element["src"], base_url)
            element["src"] = paths.get(url, url)
        if element.get("srcset"):
            rewritten = []
            for source, descriptor in srcset_entries(element["srcset"]):
                url = image_url(source, base_url)
                rewritten.append(" ".join(filter(None, (paths.get(url, url), descriptor))))
            element["srcset"] = ", ".join(rewritten)
        if element.name == "img":
            element["loading"] = "eager"
    return downloads


def semantic_content(article: Tag) -> dict:
    return {
        "headings": [element.get_text(" ", strip=True)
                     for element in article.select("h1, h2, h3, h4, h5, h6")],
        "paragraphs": [element.get_text(" ", strip=True) for element in article.find_all("p")],
        "code_blocks": [element.get_text() for element in article.find_all("pre")],
        "table_cells": [[cell.get_text(" ", strip=True) for cell in table.select("th, td")]
                        for table in article.find_all("table")],
        "list_items": [element.get_text(" ", strip=True) for element in article.find_all("li")],
    }


def counts(article: Tag) -> dict:
    return {
        "headings": len(article.select("h1, h2, h3, h4, h5, h6")),
        "paragraphs": len(article.find_all("p")),
        "code_blocks": len(article.find_all("pre")),
        "tables": len(article.find_all("table")),
        "table_cells": len(article.select("th, td")),
        "image_elements": len(article.find_all("img")),
        "list_items": len(article.find_all("li")),
    }


def download_article(kind: str, url: str, markdown_url: str | None, output_root: Path) -> bool:
    output = output_root / kind
    data, final_url, content_type = fetch(url)
    if content_type != "text/html":
        raise ValueError(f"Expected HTML at {url}, received {content_type}")
    raw_info = write_file(output / "source.html", data)
    page = BeautifulSoup(data, "html.parser")
    article = extract_article(page, kind)
    code_blocks = normalize_article(article)
    expected = semantic_content(article)
    title = article.h1.get_text(" ", strip=True)
    metadata = {
        "source_url": url,
        "final_url": final_url,
        "title": title,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "tls_verification": "system default certificate verification",
        "source_html": {"path": "source.html", **raw_info},
        "source_article_counts": counts(article),
        "code_blocks": [{"number": number, "lines": len(text.split("\n")),
                         "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}
                        for number, text in enumerate(code_blocks, 1)],
        "failures": [],
    }
    metadata["images"] = download_images(article, final_url, output)
    metadata["failures"].extend(item for item in metadata["images"] if item["status"] != "ok")
    for link in article.find_all("a", href=True):
        if not link["href"].startswith("#"):
            link["href"] = urljoin(final_url, link["href"])

    document = BeautifulSoup(
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title></title><style></style></head><body></body></html>', "html.parser"
    )
    document.title.string = title
    document.style.string = STYLE
    document.body.append(article)
    rendered = str(document).encode("utf-8")
    reloaded = BeautifulSoup(rendered, "html.parser").article
    if semantic_content(reloaded) != expected:
        raise ValueError("The saved HTML differs in headings, paragraphs, code, lists, or tables")
    metadata["saved_article_counts"] = counts(reloaded)
    metadata["semantic_verification"] = "passed"
    metadata["article_html"] = {"path": "article.html", **write_file(output / "article.html", rendered)}

    if markdown_url:
        try:
            markdown, markdown_final, markdown_type = fetch(markdown_url)
            if not markdown.lstrip().startswith(b"# Building agents"):
                raise ValueError("The official Markdown endpoint did not return the article")
            metadata["official_markdown"] = {
                "path": "source.md", "source_url": markdown_url, "final_url": markdown_final,
                "content_type": markdown_type, **write_file(output / "source.md", markdown),
            }
        except (OSError, ValueError) as error:
            metadata["failures"].append({"source_url": markdown_url, "error": str(error)})

    manifest = json.dumps(metadata, indent=2, ensure_ascii=False).encode("utf-8") + b"\n"
    write_file(output / "metadata.json", manifest)
    print(f"{kind}: {json.dumps(metadata['saved_article_counts'])}, "
          f"{len(metadata['images'])} image files, {len(metadata['failures'])} failures")
    print(output / "article.html")
    return not metadata["failures"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path(__file__).resolve().parents[1] / "drafts" / "openai-agents-sources",
    )
    options = parser.parse_args()
    success = True
    for kind, url, markdown_url in SOURCES:
        try:
            success = download_article(kind, url, markdown_url, options.output_dir.resolve()) and success
        except (OSError, ValueError) as error:
            print(f"{kind}: {error}", file=sys.stderr)
            failure = {
                "source_url": url,
                "failed_at": datetime.now(timezone.utc).isoformat(),
                "status": "failed",
                "error": str(error),
            }
            write_file(
                options.output_dir.resolve() / kind / "metadata.json",
                json.dumps(failure, indent=2, ensure_ascii=False).encode("utf-8") + b"\n",
            )
            success = False
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
