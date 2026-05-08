from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List
from urllib.parse import urlparse

import requests


BRAVE_ENDPOINT = "https://api.search.brave.com/res/v1/web/search"


@dataclass
class SearchResult:
    title: str
    url: str
    description: str
    site_name: str

    def as_dict(self) -> Dict[str, str]:
        return {
            "title": self.title,
            "url": self.url,
            "description": self.description,
            "site_name": self.site_name,
        }


def site_name_from_url(url: str) -> str:
    try:
        host = urlparse(url).netloc.lower()
        return host.replace("www.", "") or url
    except Exception:
        return url


def build_queries(equipment_class: str, subclass: str, model_code: str) -> List[str]:
    base = " ".join([equipment_class, subclass, model_code]).strip()
    return [
        f"{base} характеристики",
        f"{model_code} технические характеристики",
        f"{model_code} паспорт",
        f"{model_code} производительность мощность масса",
        f"{model_code} {subclass}".strip(),
    ]


def brave_web_search(api_key: str, query: str, count: int = 10) -> List[SearchResult]:
    if not api_key:
        raise ValueError("Не указан BRAVE_API_KEY в Streamlit Secrets.")

    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "X-Subscription-Token": api_key,
    }
    params = {
        "q": query,
        "count": max(1, min(int(count), 20)),
        "country": "RU",
        "search_lang": "ru",
        "safesearch": "moderate",
        "spellcheck": "1",
        "text_decorations": "0",
        "result_filter": "web",
    }

    response = requests.get(BRAVE_ENDPOINT, headers=headers, params=params, timeout=25)
    if response.status_code == 401:
        raise RuntimeError("Brave Search API не принял ключ. Проверьте BRAVE_API_KEY.")
    if response.status_code == 429:
        raise RuntimeError("Brave Search API вернул лимит запросов. Попробуйте позже или уменьшите количество источников.")
    response.raise_for_status()

    payload = response.json()
    items = payload.get("web", {}).get("results", []) or []
    results: List[SearchResult] = []
    for item in items:
        url = item.get("url") or ""
        title = item.get("title") or site_name_from_url(url)
        description = item.get("description") or ""
        if not url.startswith(("http://", "https://")):
            continue
        results.append(
            SearchResult(
                title=title.strip(),
                url=url.strip(),
                description=description.strip(),
                site_name=site_name_from_url(url),
            )
        )
    return results


def collect_search_results(api_key: str, equipment_class: str, subclass: str, model_code: str, max_sources: int = 10) -> List[Dict[str, str]]:
    queries = build_queries(equipment_class, subclass, model_code)
    seen_urls = set()
    collected: List[Dict[str, str]] = []

    per_query_count = min(20, max(5, int(max_sources)))
    for query in queries:
        if len(collected) >= max_sources:
            break
        results = brave_web_search(api_key, query, count=per_query_count)
        for result in results:
            if result.url in seen_urls:
                continue
            seen_urls.add(result.url)
            row = result.as_dict()
            row["query"] = query
            collected.append(row)
            if len(collected) >= max_sources:
                break

    return collected
