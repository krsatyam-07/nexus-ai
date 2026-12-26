"""DeepEval RAG evaluation runner."""
import json
import asyncio
from pathlib import Path
from deepeval import evaluate
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric, ContextualRecallMetric
from deepeval.test_case import LLMTestCase


DATASET = Path(__file__).parent.parent / "datasets" / "rag_questions.jsonl"


def load_test_cases() -> list[LLMTestCase]:
    cases = []
    with open(DATASET) as f:
        for line in f:
            item = json.loads(line)
            cases.append(
                LLMTestCase(
                    input=item["question"],
                    actual_output="",          # filled in by running against API
                    expected_output=item["expected_answer"],
                    retrieval_context=[],      # filled in by running against API
                )
            )
    return cases


def run_evaluation() -> None:
    test_cases = load_test_cases()
    metrics = [
        AnswerRelevancyMetric(threshold=0.7),
        FaithfulnessMetric(threshold=0.7),
        ContextualRecallMetric(threshold=0.7),
    ]
    evaluate(test_cases, metrics)


if __name__ == "__main__":
    run_evaluation()
