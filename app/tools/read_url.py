"""Fetch and extract text from a web page."""

from __future__ import annotations

from http import HTTPStatus

from app.utils.text_cleaning import normalize_whitespace
from app.utils.url_utils import is_blocked_host, is_valid_http_url


def read_url(
    *,
    url: str,
    timeout_seconds: int = 15,
    max_chars: int = 8000,
) -> dict[str, object]:
    try:
        import requests
        from bs4 import BeautifulSoup
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise RuntimeError(
            "read_url requires 'requests' and 'beautifulsoup4' to be installed."
        ) from exc

    if not is_valid_http_url(url):
        raise ValueError("Invalid URL. Only http/https URLs are allowed.")
    if is_blocked_host(url):
        raise ValueError("Blocked URL host.")
    if timeout_seconds <= 0 or timeout_seconds > 60:
        raise ValueError("timeout_seconds must be between 1 and 60.")
    if max_chars < 500 or max_chars > 50000:
        raise ValueError("max_chars must be between 500 and 50000.")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        )
    }
    response = requests.get(url, headers=headers, timeout=timeout_seconds)
    if response.status_code >= 400:
        return {
            "url": url,
            "title": "Inaccessible page",
            "text": "",
            "truncated": False,
            "accessible": False,
            "http_status": response.status_code,
            "http_reason": HTTPStatus(response.status_code).phrase
            if response.status_code in HTTPStatus._value2member_map_
            else "HTTP Error",
            "blocked_reason": _infer_blocked_reason(response.status_code),
        }
    content_type = (response.headers.get("content-type") or "").lower()
    if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
        raise ValueError("Unsupported content type. Only HTML pages are supported.")

    soup = BeautifulSoup(response.text, "html.parser")
    for tag_name in ("script", "style", "noscript", "nav", "footer", "header"):
        for element in soup.find_all(tag_name):
            element.decompose()

    title = normalize_whitespace(soup.title.get_text(" ", strip=True) if soup.title else "")
    text = normalize_whitespace(soup.get_text(" ", strip=True))
    if not text:
        raise ValueError("No readable text extracted from page.")
    truncated = len(text) > max_chars
    return {
        "url": url,
        "title": title or "Untitled",
        "text": text[:max_chars],
        "truncated": truncated,
        "accessible": True,
    }


def _infer_blocked_reason(status_code: int) -> str:
    if status_code == 401:
        return "authentication_required"
    if status_code == 402:
        return "paywall_or_payment_required"
    if status_code == 403:
        return "forbidden_or_bot_block"
    if status_code == 404:
        return "not_found"
    if status_code == 429:
        return "rate_limited"
    if status_code >= 500:
        return "server_error"
    return "http_error"
