"""Text cleaning, HTML sanitization, and prompt-injection defense helpers."""

from __future__ import annotations

import html
import re
from typing import Optional

from bs4 import BeautifulSoup

_WHITESPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# Heuristic patterns commonly seen in prompt injection embedded inside untrusted job posts
_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(?:all\s+)?(?:previous|prior|system)\s+instructions", re.IGNORECASE),
    re.compile(r"system\s*:\s*you\s+are\s+now", re.IGNORECASE),
    re.compile(r"<\s*/?\s*system\s*>", re.IGNORECASE),
]


def strip_html_to_text(raw_html: Optional[str]) -> str:
    """Safely convert HTML to clean plain text while removing scripts, styles, and hidden nodes."""
    if not raw_html:
        return ""
    # Unescape entities if doubly escaped (Greenhouse returns HTML-entity escaped content)
    unescaped = html.unescape(raw_html)
    soup = BeautifulSoup(unescaped, "lxml")

    for tag in soup(["script", "style", "noscript", "iframe", "object", "embed", "svg"]):
        tag.decompose()

    # Remove visibly hidden nodes (common carrier for hidden text / prompt injection)
    for node in soup.find_all(style=True):
        style = (node.get("style") or "").lower().replace(" ", "")
        if "display:none" in style or "visibility:hidden" in style or "font-size:0" in style:
            node.decompose()

    for br in soup.find_all("br"):
        br.replace_with("\n")
    for block in soup.find_all(["p", "div", "li", "h1", "h2", "h3", "h4", "h5", "tr"]):
        if block.name == "li":
            block.insert_before("\n• ")
        else:
            block.insert_before("\n")
            block.insert_after("\n")

    text = soup.get_text(separator=" ")
    return clean_text(text)


def clean_text(value: Optional[str]) -> str:
    if not value:
        return ""
    text = html.unescape(value)
    text = _CONTROL_RE.sub("", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [_WHITESPACE_RE.sub(" ", line).strip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = _MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()


def sanitize_untrusted_text(value: Optional[str], max_length: int = 8000) -> str:
    """Prepare untrusted external content (like scraped job descriptions) before passing to LLMs."""
    cleaned = clean_text(value)
    for pattern in _INJECTION_PATTERNS:
        cleaned = pattern.sub("[redacted untrusted directive]", cleaned)
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length] + "..."
    return cleaned


def sanitize_user_input(value: Optional[str], max_length: int = 2000) -> str:
    if not value:
        return ""
    cleaned = _CONTROL_RE.sub("", value).strip()
    return cleaned[:max_length]


def normalize_company_name(name: str) -> str:
    cleaned = clean_text(name)
    cleaned = re.sub(r"\b(inc\.?|llc\.?|ltd\.?|pvt\.?\s*ltd\.?|corp\.?|corporation|technologies\s+pvt)\b", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip().lower()


def normalize_title(title: str) -> str:
    cleaned = clean_text(title).lower()
    cleaned = re.sub(r"[^a-z0-9+#.\s]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()
