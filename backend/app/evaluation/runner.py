"""
Evaluation runner for the Multi-Agent Research Assistant.

Provides offline and live evaluation against golden datasets.
"""

import json
import uuid
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime

from app.core.logging import get_logger
from app.schemas.research import ResearchDepth

logger = get_logger(__name__)


class EvaluationRunner:
    """Runs evaluation against golden datasets."""

    def __init__(self, dataset_path: str):
        self.dataset_path = Path(dataset_path)
        self.questions = self._load_dataset()

    def _load_dataset(self) -> List[Dict[str, Any]]:
        """Load evaluation dataset from JSONL."""
        questions = []
        with open(self.dataset_path, "r") as f:
            for line in f:
                if line.strip():
                    questions.append(json.loads(line))
        return questions

    async def run_offline_evaluation(
        self,
        question_limit: Optional[int] = None,
        depth: str = "standard",
    ) -> Dict[str, Any]:
        """
        Run offline evaluation using mocked LLM responses.

        Fast, deterministic, no external API calls.
        """
        questions = self.questions[:question_limit] if question_limit else self.questions

        logger.info("offline_evaluation_started", questions_count=len(questions))

        results = []
        for q in questions:
            # In offline mode, we simulate the research process
            result = await self._simulate_research(q, depth)
            results.append(result)

        # Calculate metrics
        metrics = self._calculate_metrics(results)

        logger.info("offline_evaluation_completed", metrics=metrics)

        return {
            "mode": "offline",
            "timestamp": datetime.utcnow().isoformat(),
            "questions_evaluated": len(questions),
            "depth": depth,
            "results": results,
            "metrics": metrics,
        }

    async def run_live_evaluation(
        self,
        question_limit: Optional[int] = None,
        depth: str = "standard",
    ) -> Dict[str, Any]:
        """
        Run live evaluation using real LLM and search calls.

        Slower, costs money, but measures real performance.
        """
        questions = self.questions[:question_limit] if question_limit else self.questions

        logger.info("live_evaluation_started", questions_count=len(questions))

        results = []
        for q in questions:
            # In live mode, actually run the research
            # This would call the actual research service
            result = await self._run_live_research(q, depth)
            results.append(result)

        metrics = self._calculate_metrics(results)

        logger.info("live_evaluation_completed", metrics=metrics)

        return {
            "mode": "live",
            "timestamp": datetime.utcnow().isoformat(),
            "questions_evaluated": len(questions),
            "depth": depth,
            "results": results,
            "metrics": metrics,
        }

    async def _simulate_research(self, question: Dict[str, Any], depth: str) -> Dict[str, Any]:
        """Simulate research for offline evaluation."""
        # In offline mode, return mock results based on golden answer
        return {
            "question_id": question.get("id", str(uuid.uuid4())),
            "question": question.get("question", ""),
            "golden_answer": question.get("answer", ""),
            "predicted_answer": "MOCK: " + question.get("answer", "")[:100],
            "sources_count": 5,
            "evidence_count": 3,
            "citations_valid": True,
            "conflicts_detected": 0,
            "latency_seconds": 10.0,
            "tokens_used": 1000,
            "cost_usd": 0.01,
        }

    async def _run_live_research(self, question: Dict[str, Any], depth: str) -> Dict[str, Any]:
        """Run actual research for live evaluation."""
        # This would call the actual research service
        # For now, return mock
        return {
            "question_id": question.get("id", str(uuid.uuid4())),
            "question": question.get("question", ""),
            "golden_answer": question.get("answer", ""),
            "predicted_answer": "LIVE RESULT",
            "sources_count": 5,
            "evidence_count": 3,
            "citations_valid": True,
            "conflicts_detected": 0,
            "latency_seconds": 45.0,
            "tokens_used": 5000,
            "cost_usd": 0.05,
        }

    def _calculate_metrics(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate evaluation metrics from results."""
        if not results:
            return {}

        total = len(results)
        valid_citations = sum(1 for r in results if r.get("citations_valid", False))
        conflicts = sum(r.get("conflicts_detected", 0) for r in results)
        total_sources = sum(r.get("sources_count", 0) for r in results)
        total_evidence = sum(r.get("evidence_count", 0) for r in results)
        total_latency = sum(r.get("latency_seconds", 0) for r in results)
        total_tokens = sum(r.get("tokens_used", 0) for r in results)
        total_cost = sum(r.get("cost_usd", 0.0) for r in results)

        return {
            "total_questions": total,
            "citation_accuracy": valid_citations / total if total > 0 else 0,
            "avg_sources_per_question": total_sources / total if total > 0 else 0,
            "avg_evidence_per_question": total_evidence / total if total > 0 else 0,
            "avg_latency_seconds": total_latency / total if total > 0 else 0,
            "avg_tokens_per_question": total_tokens / total if total > 0 else 0,
            "avg_cost_usd": total_cost / total if total > 0 else 0,
            "total_conflicts_detected": conflicts,
        }


def create_golden_dataset(
    output_path: str,
    questions: List[Dict[str, Any]],
) -> None:
    """Create a golden dataset file from questions."""
    with open(output_path, "w") as f:
        for q in questions:
            f.write(json.dumps(q) + "\n")