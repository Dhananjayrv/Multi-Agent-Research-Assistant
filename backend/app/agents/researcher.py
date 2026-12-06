"""
Researcher Agent - Executes research tasks for sub-questions.

Performs web search, document retrieval, and local model summarization.
Runs in parallel via LangGraph Send API.
"""

from typing import Dict, Any, List, Optional
from uuid import uuid4
from datetime import datetime

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field

from app.orchestration.state import ResearchState, Source, Evidence
from app.core.logging import get_logger

logger = get_logger(__name__)


class ResearcherOutput(BaseModel):
    """Researcher agent output."""
    sub_question_id: str = Field(description="ID of the sub-question")
    sources: List[Source] = Field(default_factory=list, description="Collected sources")
    evidence: List[Evidence] = Field(default_factory=list, description="Extracted evidence")
    step_count: int = Field(default=0, description="Number of steps taken")
    errors: List[str] = Field(default_factory=list, description="Errors encountered")


RESEARCHER_SYSTEM_PROMPT = """You are a research agent. Your job is to research a specific sub-question by:

1. Searching the web (DuckDuckGo) and arXiv for relevant sources
2. Fetching and extracting content from top results
3. Summarizing findings using a local Ollama model
4. Extracting specific evidence with exact excerpts and offsets

Guidelines:
1. Search for the sub-question using provided search tools
2. For each source, extract the most relevant passages
3. Record exact excerpt text with character offsets
4. Generate content hashes for deduplication
5. Focus on factual, verifiable information
6. Note publication dates and source credibility

Output ONLY the JSON object matching the ResearcherOutput schema."""


async def researcher_node(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Researcher node - processes a single sub-question.

    Runs in parallel via LangGraph Send API.
    """
    from app.agents.llm import get_local_llm
    from app.tools.search import web_search, arxiv_search
    from app.tools.fetch import fetch_url
    from app.tools.credibility import score_source

    sub_question = payload.get("sub_question", {})
    local_model = payload.get("local_model", "llama3.1:8b")
    sources_per_subquestion = payload.get("sources_per_subquestion", 5)
    preferred_domains = payload.get("preferred_domains", [])
    document_ids = payload.get("document_ids", [])

    sq_id = sub_question.get("id", str(uuid4()))
    sq_text = sub_question.get("question", "")

    logger.info("researcher_starting", sub_question_id=sq_id, question=sq_text[:100])

    try:
        # Initialize local LLM for summarization
        local_llm = get_local_llm(local_model)

        # Search for sources
        sources = []

        # Web search
        web_results = await web_search(sq_text, max_results=sources_per_subquestion)
        for result in web_results:
            source = await _process_web_source(result, preferred_domains)
            if source:
                sources.append(source)

        # arXiv search
        arxiv_results = await arxiv_search(sq_text, max_results=min(3, sources_per_subquestion))
        for result in arxiv_results:
            source = await _process_arxiv_source(result)
            if source:
                sources.append(source)

        # Limit sources
        sources = sources[:sources_per_subquestion]

        # Extract evidence from sources
        evidence = []
        for source in sources:
            source_evidence = await _extract_evidence(source, sq_text, local_llm)
            evidence.extend(source_evidence)

        logger.info(
            "researcher_completed",
            sub_question_id=sub_question.get("id"),
            sources_count=len(sources),
            evidence_count=len(evidence),
        )

        return {
            "sources": [dict(s) for s in sources],
            "evidence": [dict(e) for e in evidence],
            "step_count": 1,
            "errors": [],
        }

    except Exception as e:
        logger.error("researcher_failed", error=str(e))
        return {
            "sources": [],
            "evidence": [],
            "step_count": 0,
            "errors": [str(e)],
        }


async def _process_web_source(result: Dict[str, Any], preferred_domains: List[str]) -> Optional[Dict[str, Any]]:
    """Process a web search result into a source."""
    from app.tools.fetch import fetch_url
    from app.tools.credibility import score_source
    import hashlib

    url = result.get("url", "")
    if not url:
        return None

    # Check domain preference
    domain = url.split("/")[2] if len(url.split("/")) > 2 else ""
    if preferred_domains and domain not in preferred_domains:
        # Still include but with lower priority
        pass

    # Fetch content
    content = await fetch_url(url)
    if not content or len(content) < 100:
        return None

    # Score source
    credibility = score_source(url, content)

    content_hash = hashlib.sha256(content.encode()).hexdigest()

    return {
        "source_id": str(uuid4()),
        "url": url,
        "title": result.get("title", "Untitled"),
        "source_type": "web",
        "credibility_score": credibility["trust_score"],
        "authority_score": credibility["authority"],
        "relevance_score": credibility["relevance"],
        "recency_score": credibility["recency"],
        "publication_date": None,
        "domain": domain,
        "content": content[:10000],  # Truncate for storage
        "content_hash": content_hash,
        "is_off_topic": False,
        "metadata": {"search_snippet": result.get("snippet", "")},
    }


async def _process_arxiv_source(result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Process an arXiv result into a source."""
    import hashlib

    url = result.get("url", "")
    content = result.get("summary", "")

    if not content or len(content) < 100:
        return None

    content_hash = hashlib.sha256(content.encode()).hexdigest()

    # arXiv sources get high authority
    return {
        "source_id": str(uuid4()),
        "url": url,
        "title": result.get("title", "Untitled"),
        "source_type": "arxiv",
        "credibility_score": 8.5,
        "authority_score": 9.0,
        "relevance_score": 7.0,
        "recency_score": 7.0,
        "publication_date": result.get("published"),
        "domain": "arxiv.org",
        "content": content[:10000],
        "content_hash": content_hash,
        "is_off_topic": False,
        "metadata": {
            "authors": result.get("authors", []),
            "categories": result.get("categories", []),
        },
    }


async def _extract_evidence(
    source: Dict[str, Any],
    sub_question: str,
    local_llm,
) -> List[Dict[str, Any]]:
    """Extract evidence from source content relevant to sub-question."""
    import hashlib

    content = source.get("content", "")
    if not content or len(content) < 50:
        return []

    # Simple evidence extraction - in production use more sophisticated NLP
    # Split content into sentences and find relevant ones
    sentences = content.split(". ")
    evidence_list = []

    for i, sentence in enumerate(sentences):
        if len(sentence) < 30:
            continue

        # Simple relevance check - in production use embedding similarity
        if any(keyword in sentence.lower() for keyword in sub_question.lower().split()):
            excerpt = sentence.strip()
            if not excerpt.endswith("."):
                excerpt += "."

            # Calculate offsets (approximate)
            offset_start = content.find(excerpt)
            if offset_start == -1:
                offset_start = 0
            offset_end = offset_start + len(excerpt)

            excerpt_hash = hashlib.sha256(excerpt.encode()).hexdigest()

            evidence = {
                "evidence_id": str(uuid4()),
                "source_id": source["source_id"],
                "claim": excerpt,
                "excerpt": excerpt,
                "offset_start": offset_start,
                "offset_end": offset_end,
                "content_hash": excerpt_hash,
                "verification_status": "verification_unavailable",
                "supporting_sources": [],
                "contradicting_sources": [],
            }
            evidence_list.append(evidence)

            if len(evidence_list) >= 3:  # Limit per source
                break

    return evidence_list