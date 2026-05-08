from __future__ import annotations

import re
from typing import Dict, List

import requests
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36"
    )
}


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text or "")
    return text.strip()


def fetch_page_text(url: str, max_chars: int = 16000) -> str:
    try:
        response = requests.get(url, headers=HEADERS, timeout=25, allow_redirects=True)
        content_type = response.headers.get("content-type", "").lower()
        response.raise_for_status()
    except Exception:
        return ""

    if "application/pdf" in content_type or url.lower().endswith(".pdf"):
        return ""

    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "svg"]):
        tag.extract()

    title = clean_text(soup.title.get_text(" ")) if soup.title else ""
    tables = []
    for table in soup.find_all("table")[:15]:
        tables.append(clean_text(table.get_text(" | ")))

    body_text = clean_text(soup.get_text(" "))
    text = clean_text(" ".join([title] + tables + [body_text]))
    return text[:max_chars]


def build_source_documents(search_results: List[Dict[str, str]], max_chars_per_source: int = 16000) -> List[Dict[str, str]]:
    documents: List[Dict[str, str]] = []
    for item in search_results:
        page_text = fetch_page_text(item["url"], max_chars=max_chars_per_source)
        fallback_text = clean_text(f'{item.get("title", "")} {item.get("description", "")}')
        text_for_analysis = page_text if len(page_text) >= 300 else fallback_text
        documents.append(
            {
                **item,
                "page_text": page_text,
                "text_for_analysis": text_for_analysis,
                "status": "Страница загружена" if page_text else "Использован сниппет из поиска",
            }
        )
    return documents
