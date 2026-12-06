"""
Deterministic source credibility scoring.

Provides transparent, reproducible scoring without LLM calls.
"""

from typing import Dict, Any, List, Optional
from urllib.parse import urlparse
from datetime import datetime, timezone

from app.core.logging import get_logger

logger = get_logger(__name__)

# Authority scores for known domains (0-10 scale)
DOMAIN_AUTHORITY = {
    # Government
    "gov": 9.5,
    "gov.uk": 9.5,
    "europa.eu": 9.0,
    # Academic
    "arxiv.org": 9.0,
    "pubmed.ncbi.nlm.nih.gov": 9.5,
    "scholar.google.com": 8.0,
    "ieee.org": 9.0,
    "acm.org": 9.0,
    "springer.com": 8.5,
    "elsevier.com": 8.5,
    "nature.com": 9.5,
    "science.org": 9.5,
    # News (reputable)
    "reuters.com": 9.0,
    "apnews.com": 9.0,
    "bbc.com": 9.0,
    "npr.org": 8.5,
    "nytimes.com": 8.5,
    "wsj.com": 8.5,
    "economist.com": 8.5,
    "ft.com": 8.5,
    "washingtonpost.com": 8.0,
    "theguardian.com": 8.0,
    # Tech
    "github.com": 7.0,
    "stackoverflow.com": 7.0,
    "docs.python.org": 8.0,
    "docs.microsoft.com": 8.0,
    "developer.mozilla.org": 8.5,
    "cloud.google.com": 8.0,
    "aws.amazon.com": 8.0,
    # Encyclopedias
    "wikipedia.org": 6.0,
    "britannica.com": 8.0,
    # Default
    "default": 5.0,
}

DEFAULT_AUTHORITY = 5.0


def get_domain_authority(url: str) -> float:
    """Get authority score for a domain."""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        # Remove www prefix
        if domain.startswith("www."):
            domain = domain[4:]

        # Check exact matches first
        if domain in DOMAIN_AUTHORITY:
            return DOMAIN_AUTHORITY[domain]

        # Check suffix matches
        for suffix, score in DOMAIN_AUTHORITY.items():
            if domain.endswith("." + suffix) or domain == suffix:
                return score

        return DEFAULT_AUTHORITY
    except Exception:
        return DEFAULT_AUTHORITY


def calculate_relevance(content: str, query: str) -> float:
    """Calculate relevance score based on query term overlap."""
    if not content or not query:
        return 0.0

    query_terms = set(query.lower().split())
    content_lower = content.lower()

    if not query_terms:
        return 0.0

    matches = sum(1 for term in query_terms if term in content_lower)
    relevance = matches / len(query_terms)

    # Boost for multiple occurrences
    total_occurrences = sum(content_lower.count(term) for term in query_terms)
    if total_occurrences > len(query_terms):
        relevance = min(1.0, relevance * 1.2)

    return min(1.0, max(0.0, relevance))


def calculate_recency(publication_date: Optional[str]) -> float:
    """Calculate recency score (1.0 = recent, 0.0 = old)."""
    if not publication_date:
        return 0.5  # Neutral for unknown dates

    try:
        pub_date = datetime.fromisoformat(publication_date.replace("Z", "+00:00"))
        if pub_date.tzinfo is None:
            pub_date = pub_date.replace(tzinfo=timezone.utc)

        now = datetime.now(timezone.utc)
        age_days = (now - pub_date).days

        # Exponential decay: 1.0 at 0 days, 0.5 at ~1 year, 0.1 at ~5 years
        if age_days <= 0:
            return 1.0
        elif age_days <= 30:
            return 0.9
        elif age_days <= 90:
            return 0.8
        elif age_days <= 180:
            return 0.7
        elif age_days <= 365:
            return 0.6
        elif age_days <= 730:
            return 0.4
        elif age_days <= 1825:
            return 0.2
        else:
            return 0.1
    except Exception:
        return 0.5


def calculate_trust_score(
    authority: float,
    relevance: float,
    recency: float,
    weights: tuple = (0.4, 0.35, 0.25),
) -> float:
    """Calculate combined trust score."""
    a_w, r_w, rec_w = weights
    score = authority * a_w + relevance * 10 * r_w + recency * 10 * rec_w
    return max(0.0, min(10.0, score))


def score_source(
    url: str,
    content: str,
    query: str = "",
    source_data: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    Score a source for credibility.

    Returns dict with authority, relevance, recency, and trust_score.
    """
    # Authority (0-10)
    authority = get_domain_authority(url)

    # Relevance (0-1)
    relevance = calculate_relevance(content, query) if query else 0.5

    # Recency (0-1)
    pub_date = source_data.get("publication_date") if source_data else None
    recency = calculate_recency(pub_date) if pub_date else 0.5

    # Trust score (0-10)
    trust_score = calculate_trust_score(authority, relevance, recency)

    return {
        "authority": authority,
        "relevance": relevance,
        "recency": recency,
        "trust_score": round(trust_score, 2),
    }


def deduplicate_sources(sources: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Deduplicate sources by URL and content hash."""
    seen_urls = set()
    seen_hashes = set()
    unique = []

    for source in sources:
        url = source.get("url", "")
        content_hash = source.get("content_hash", "")

        if url in seen_urls:
            continue
        if content_hash and content_hash in seen_hashes:
            continue

        seen_urls.add(url)
        if content_hash:
            seen_hashes.add(content_hash)
        unique.append(source)

    return unique