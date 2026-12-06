"""Название, фото и цена товара по ссылке: из Open Graph, микроразметки и JSON-LD страницы."""
import html
import ipaddress
import json
import re
import socket
import urllib.request
from urllib.parse import urljoin, urlsplit

MAX_BYTES = 1_500_000
TIMEOUT = 6
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; SecretSantaBot/1.0; +https://t.me/secret_santa_aiymkoos_bot)",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "ru,kk;q=0.9,en;q=0.8",
}


class PreviewError(Exception):
    pass


def check_public(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
        raise PreviewError("bad_url")
    try:
        infos = socket.getaddrinfo(parts.hostname, parts.port or (443 if parts.scheme == "https" else 80))
    except socket.gaierror as e:
        raise PreviewError("dns") from e
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:
            raise PreviewError("private_address")


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_public(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


opener = urllib.request.build_opener(SafeRedirect)


def meta(page: str, *names: str) -> str | None:
    for name in names:
        for pattern in (
            rf'<meta[^>]+(?:property|name|itemprop)=["\']{re.escape(name)}["\'][^>]*content=["\']([^"\']+)',
            rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name|itemprop)=["\']{re.escape(name)}["\']',
        ):
            match = re.search(pattern, page, re.I)
            if match:
                return html.unescape(match.group(1)).strip()
    return None


def json_ld_price(page: str) -> float | None:
    for block in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page, re.I | re.S):
        try:
            data = json.loads(block.strip())
        except ValueError:
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                for key in ("price", "lowPrice"):
                    if key in item:
                        try:
                            return float(str(item[key]).replace(" ", "").replace(",", "."))
                        except ValueError:
                            pass
                stack.extend(v for v in item.values() if isinstance(v, (dict, list)))
    return None


def to_price(value) -> int | None:
    if value is None:
        return None
    try:
        number = float(str(value).replace("\xa0", "").replace(" ", "").replace(",", "."))
    except ValueError:
        return None
    return int(round(number)) if number > 0 else None


def preview(url: str) -> dict:
    check_public(url)
    request = urllib.request.Request(url, headers=HEADERS)
    try:
        with opener.open(request, timeout=TIMEOUT) as response:
            if "html" not in (response.headers.get("Content-Type") or ""):
                raise PreviewError("not_html")
            raw = response.read(MAX_BYTES)
            charset = response.headers.get_content_charset() or "utf-8"
            final_url = response.geturl()
    except PreviewError:
        raise
    except Exception as e:
        raise PreviewError("fetch_failed") from e
    page = raw.decode(charset, errors="replace")

    title = meta(page, "og:title", "twitter:title")
    if not title:
        match = re.search(r"<title[^>]*>(.*?)</title>", page, re.I | re.S)
        title = html.unescape(match.group(1)).strip() if match else None
    photo = meta(page, "og:image", "twitter:image")
    price = to_price(meta(page, "product:price:amount", "og:price:amount", "price")) or to_price(json_ld_price(page))
    if not title:
        raise PreviewError("nothing_found")
    return {
        "title": re.sub(r"\s+", " ", title)[:200],
        "price": price,
        "comment": "",
        "photo": urljoin(final_url, photo) if photo and urljoin(final_url, photo).startswith("https://") else None,
    }
