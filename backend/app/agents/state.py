"""Shared typed state for the LangGraph multi-agent workflow."""
from typing import Any
from typing_extensions import TypedDict


class AgentState(TypedDict):
    run_id: str
    project_id: str
    user_request: str
    plan: list[str]                   # Planner output: list of sub-tasks
    retrieved_evidence: list[dict]    # Research output: relevant chunks
    analysis: dict[str, Any]          # Analysis output: findings
    verification_results: list[dict]  # Verifier output
    final_report: dict[str, Any]      # Report agent output
    errors: list[str]
    iteration_count: int
    report_s3_key: str
