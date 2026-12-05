"""Produce search links without fetching stores, prices or personal data."""
from urllib.parse import urlencode


def search_links(query: str) -> dict[str, str]:
    query = query.strip()
    if not query:
        return {}
    return {
        "kaspi": "https://kaspi.kz/shop/search/?" + urlencode({"text": query}),
        "wildberries": "https://www.wildberries.kz/catalog/0/search.aspx?" + urlencode({"search": query}),
    }
