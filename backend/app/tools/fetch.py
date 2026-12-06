"""
URL fetching and content extraction tools.

Provides safe HTTP fetching with SSRF protection and content extraction.
"""

import re
from typing import Optional, Dict, Any
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.logging import get_logger
from app.core.settings import get_settings

logger = get_logger(__name__)
settings = get_settings()

# SSRF Protection
PRIVATE_IP_RANGES = [
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "127.0.0.0/8",
    "169.254.0.0/16",
    "::1/128",
    "fe80::/10",
]

BLOCKED_DOMAINS = [
    "localhost",
    "localhost.localdomain",
    "169.254.169.254",  # AWS metadata
    "metadata.google.internal",  # GCP metadata
]

MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB
MAX_REDIRECTS = 5
REQUEST_TIMEOUT = 30


def is_url_allowed(url: str) -> bool:
    """Check if URL is allowed (SSRF protection)."""
    try:
        parsed = urlparse(url)

        # Check scheme
        if parsed.scheme not in ("http", "https"):
            return False

        # Check blocked domains
        hostname = parsed.hostname or ""
        if hostname in BLOCKED_DOMAINS:
            return False

        # Check private IP ranges
        # Note: In production, use ipaddress module for proper CIDR checking
        if hostname.startswith(("10.", "172.16.", "172.17.", "172.18.", "172.19.", "172.20.", "172.21.", "172.22.", "172.23.", "172.24.", "172.25.", "172.26.", "172.27.", "172.28.", "172.29.", "172.30.", "172.31.", "192.168.", "127.")):
            return False

        return True
    except Exception:
        return False


async def fetch_url(
    url: str,
    timeout: int = REQUEST_TIMEOUT,
    max_content_length: int = MAX_CONTENT_LENGTH,
    follow_redirects: bool = True,
) -> Optional[str]:
    """
    Fetch URL content with SSRF protection.

    Returns extracted text content or None on failure.
    """
    if not is_url_allowed(url):
        logger.warning("url_blocked_ssrf", url=url)
        return None

    logger.info("fetching_url", url=url)

    try:
        headers = {
            "User-Agent": "MARA Research Bot/1.0 (+https://github.com/Dhananjayrv/Multi-Agent-Research-Assistant)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=follow_redirects,
            max_redirects=MAX_REDIRECTS,
            headers=headers,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()

            # Check content length
            content_length = response.headers.get("content-length")
            if content_length and int(content_length) > max_content_length:
                logger.warning("content_too_large", url=url, size=content_length)
                return None

            # Check content type
            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type and "text/plain" not in content_type:
                logger.warning("unsupported_content_type", url=url, content_type=content_type)
                return None

            content = response.text

            if len(content) > max_content_length:
                content = content[:max_content_length]

            logger.info("url_fetched", url=url, length=len(content))
            return content

    except httpx.TimeoutException:
        logger.warning("fetch_timeout", url=url)
        return None
    except httpx.TooManyRedirects:
        logger.warning("too_many_redirects", url=url)
        return None
    except httpx.HTTPStatusError as e:
        logger.warning("http_error", url=url, status=e.response.status_code)
        return None
    except Exception as e:
        logger.error("fetch_failed", url=url, error=str(e))
        return None


def extract_text(html: str) -> str:
    """Extract clean text from HTML."""
    try:
        soup = BeautifulSoup(html, "html.parser")

        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header", "aside"]):
            script.decompose()

        # Get text
        text = soup.get_text(separator="\n", strip=True)

        # Clean up whitespace
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        text = "\n".join(lines)

        return text
    except Exception as e:
        logger.error("html_extraction_failed", error=str(e))
        return ""


def extract_main_content(html: str) -> Dict[str, Any]:
    """Extract main content from HTML using readability-like approach."""
    try:
        soup = BeautifulSoup(html, "html.parser")

        # Remove unwanted elements
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "advertisement", "ads"]):
            tag.decompose()

        # Try to find main content
        main_candidates = [
            soup.find("main"),
            soup.find("article"),
            soup.find("div", class_=re.compile(r"(content|post|article|entry)", re.I)),
            soup.find("div", id=re.compile(r"(content|post|article|entry)", re.I)),
        ]

        main_content = None
        for candidate in main_candidates:
            if candidate and len(candidate.get_text(strip=True)) > 200:
                main_content = candidate
                break

        if not main_content:
            main_content = soup.find("body") or soup

        # Extract text
        text = main_content.get_text(separator="\n", strip=True) if main_content else soup.get_text(separator="\n", strip=True)

        # Get title
        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else ""

        # Get meta description
        meta_desc = soup.find("meta", attrs={"name": "description"})
        description = meta_desc.get("content", "") if meta_desc else ""

        return {
            "title": title,
            "description": description,
            "text": text,
            "word_count": len(text.split()),
        }

    except Exception as e:
        logger.error("content_extraction_failed", error=str(e))
        return {
            "title": "",
            "description": "",
            "text": "",
            "word_count": 0,
        }