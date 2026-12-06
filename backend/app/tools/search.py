"""
Web search tools for the Multi-Agent Research Assistant.

Provides DuckDuckGo and arXiv search capabilities.
"""

from typing import List, Dict, Any, Optional
import asyncio
import json

from ddgs import DDGS
import arxiv

from app.core.logging import get_logger
from app.core.settings import get_settings

logger = get_logger(__name__)
settings = get_settings()


async def web_search(
    query: str,
    max_results: int = 10,
    region: str = "wt-wt",
    safesearch: str = "moderate",
) -> List[Dict[str, Any]]:
    """
    Search the web using DuckDuckGo.

    Returns list of results with title, url, snippet.
    """
    logger.info("web_search_starting", query=query[:100], max_results=max_results)

    try:
        # Run DDGS in thread pool since it's synchronous
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            lambda: list(DDGS().text(
                query,
                region=region,
                safesearch=safesearch,
                max_results=max_results,
            ))
        )

        formatted = []
        for r in results:
            formatted.append({
                "title": r.get("title", ""),
                "url": r.get("href", ""),
                "snippet": r.get("body", ""),
            })

        logger.info("web_search_completed", results_count=len(formatted))
        return formatted

    except Exception as e:
        logger.error("web_search_failed", error=str(e))
        return []


async def arxiv_search(
    query: str,
    max_results: int = 10,
    sort_by: str = "relevance",
) -> List[Dict[str, Any]]:
    """
    Search arXiv for academic papers.

    Returns list of papers with title, authors, summary, url.
    """
    logger.info("arxiv_search_starting", query=query[:100], max_results=max_results)

    try:
        sort_map = {
            "relevance": arxiv.SortCriterion.Relevance,
            "last_updated": arxiv.SortCriterion.LastUpdatedDate,
            "submitted": arxiv.SortCriterion.SubmittedDate,
        }

        client = arxiv.Client()
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=sort_map.get(sort_by, arxiv.SortCriterion.Relevance),
        )

        results = []
        for paper in client.results(search):
            results.append({
                "title": paper.title,
                "authors": [str(a) for a in paper.authors],
                "summary": paper.summary,
                "url": paper.entry_id,
                "pdf_url": paper.pdf_url,
                "published": paper.published.isoformat() if paper.published else None,
                "categories": paper.categories,
            })

        logger.info("arxiv_search_completed", results_count=len(results))
        return results

    except Exception as e:
        logger.error("arxiv_search_failed", error=str(e))
        return []


async def tavily_search(
    query: str,
    max_results: int = 10,
    search_depth: str = "basic",
    include_domains: Optional[List[str]] = None,
    exclude_domains: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Search using Tavily API (requires API key).

    More accurate than DuckDuckGo but requires API key.
    """
    from app.core.settings import get_settings

    settings = get_settings()
    if not settings.TAVILY_API_KEY:
        logger.warning("tavily_api_key_not_configured")
        return []

    try:
        import httpx

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": settings.TAVILY_API_KEY,
                    "query": query,
                    "max_results": max_results,
                    "search_depth": search_depth,
                    "include_domains": include_domains or [],
                    "exclude_domains": exclude_domains or [],
                    "include_answer": True,
                    "include_raw_content": False,
                },
            )
            response.raise_for_status()
            data = response.json()

            results = []
            for r in data.get("results", []):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "snippet": r.get("content", ""),
                    "score": r.get("score", 0),
                })

            logger.info("tavily_search_completed", results_count=len(results))
            return results

    except Exception as e:
        logger.error("tavily_search_failed", error=str(e))
        return []