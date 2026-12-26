"""LangGraph workflow graph — wires together all 5 agent nodes."""
import json
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from langgraph.graph import StateGraph, END

from app.agents.state import AgentState
from app.agents.nodes import (
    planner_node,
    research_node,
    analysis_node,
    verification_node,
    report_node,
    should_re_research,
)
from app.services.s3 import S3Service

logger = logging.getLogger(__name__)
s3 = S3Service()


def _build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_node)
    graph.add_node("research", research_node)
    graph.add_node("analysis", analysis_node)
    graph.add_node("verification", verification_node)
    graph.add_node("report", report_node)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "research")
    graph.add_edge("research", "analysis")
    graph.add_edge("analysis", "verification")
    graph.add_conditional_edges(
        "verification",
        should_re_research,
        {"research": "research", "report": "report"},
    )
    graph.add_edge("report", END)

    return graph


_compiled_graph = _build_graph().compile()


async def run_workflow(
    run_id: str,
    project_id: str,
    user_request: str,
    db: AsyncSession,
) -> dict:
    initial_state: AgentState = {
        "run_id": run_id,
        "project_id": project_id,
        "user_request": user_request,
        "plan": [],
        "retrieved_evidence": [],
        "analysis": {},
        "verification_results": [],
        "final_report": {},
        "errors": [],
        "iteration_count": 0,
        "report_s3_key": "",
    }

    logger.info("Starting workflow run %s for project %s", run_id, project_id)
    final_state = await _compiled_graph.ainvoke(initial_state)

    # Save report to S3
    report_key = f"projects/{project_id}/reports/{run_id}.json"
    await s3.upload_json(report_key, final_state["final_report"])
    final_state["report_s3_key"] = report_key

    logger.info("Workflow %s complete — report at s3://%s", run_id, report_key)
    return final_state
