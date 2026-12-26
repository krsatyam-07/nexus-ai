"""LangGraph agent node functions — one per specialized agent."""
import json
import logging
from app.agents.state import AgentState
from app.services.bedrock import BedrockService

logger = logging.getLogger(__name__)
bedrock = BedrockService()

MAX_ITERATIONS = 3


# ── Helper ────────────────────────────────────────────────────────────

async def _llm(system: str, user: str) -> str:
    response = await bedrock.chat(
        messages=[{"role": "user", "content": user}],
        system=system,
    )
    return response["content"]


# ── Agent Nodes ───────────────────────────────────────────────────────

async def planner_node(state: AgentState) -> AgentState:
    """Break the user request into a list of research sub-tasks."""
    logger.info("[Planner] Planning for run %s", state["run_id"])

    system = (
        "You are a planning agent. Given a user request, decompose it into "
        "3-5 specific research questions that can be answered from documents. "
        "Return a JSON array of strings."
    )
    user = f"User request: {state['user_request']}"
    raw = await _llm(system, user)

    try:
        plan = json.loads(raw)
        if not isinstance(plan, list):
            plan = [state["user_request"]]
    except json.JSONDecodeError:
        plan = [state["user_request"]]

    logger.info("[Planner] Created %d sub-tasks", len(plan))
    return {**state, "plan": plan}


async def research_node(state: AgentState) -> AgentState:
    """Retrieve document evidence for each sub-task via RAG (injected via MCP)."""
    logger.info("[Research] Retrieving evidence for %d tasks", len(state["plan"]))

    # In production, this calls the MCP search_knowledge_base tool.
    # For now we pass a placeholder — the retrieval is done in the RAG service.
    evidence: list[dict] = []
    for task in state["plan"]:
        evidence.append({
            "task": task,
            "chunks": [],  # Populated by MCP tool call in full implementation
            "note": "Evidence retrieval via MCP search_knowledge_base",
        })

    return {**state, "retrieved_evidence": evidence}


async def analysis_node(state: AgentState) -> AgentState:
    """Analyze the retrieved evidence and produce structured findings."""
    logger.info("[Analysis] Analyzing evidence")

    evidence_text = json.dumps(state["retrieved_evidence"], indent=2)
    system = (
        "You are an analysis agent. Analyze the provided evidence and produce "
        "structured findings. Return JSON with keys: summary, findings (list), "
        "risks (list), recommendations (list)."
    )
    user = (
        f"User request: {state['user_request']}\n\n"
        f"Evidence:\n{evidence_text}"
    )
    raw = await _llm(system, user)

    try:
        analysis = json.loads(raw)
    except json.JSONDecodeError:
        analysis = {"summary": raw, "findings": [], "risks": [], "recommendations": []}

    return {**state, "analysis": analysis}


async def verification_node(state: AgentState) -> AgentState:
    """Verify that findings are supported by retrieved evidence."""
    logger.info("[Verification] Verifying findings (iteration %d)", state["iteration_count"])

    system = (
        "You are a verification agent. For each finding, check whether it is "
        "supported by the evidence. Return JSON: list of objects with keys "
        "'finding', 'supported' (bool), 'confidence' (0-1), 'note'."
    )
    user = (
        f"Findings: {json.dumps(state['analysis'].get('findings', []))}\n"
        f"Evidence: {json.dumps(state['retrieved_evidence'])}"
    )
    raw = await _llm(system, user)

    try:
        results = json.loads(raw)
        if not isinstance(results, list):
            results = []
    except json.JSONDecodeError:
        results = []

    return {
        **state,
        "verification_results": results,
        "iteration_count": state["iteration_count"] + 1,
    }


async def report_node(state: AgentState) -> AgentState:
    """Generate the final structured report."""
    logger.info("[Report] Generating final report")

    system = (
        "You are a report-writing agent. Generate a comprehensive, well-structured "
        "technical report in Markdown format based on the analysis and evidence. "
        "Include: Executive Summary, Findings, Evidence References, Risks, "
        "Recommendations, and Conclusion."
    )
    user = (
        f"User request: {state['user_request']}\n\n"
        f"Analysis: {json.dumps(state['analysis'])}\n\n"
        f"Verification: {json.dumps(state['verification_results'])}"
    )
    report_md = await _llm(system, user)

    final_report = {
        "markdown": report_md,
        "summary": state["analysis"].get("summary", ""),
        "findings_count": len(state["analysis"].get("findings", [])),
        "risks_count": len(state["analysis"].get("risks", [])),
    }

    return {**state, "final_report": final_report}


# ── Routing ───────────────────────────────────────────────────────────

def should_re_research(state: AgentState) -> str:
    """After verification: re-research if unsupported findings and under iteration limit."""
    if state["iteration_count"] >= MAX_ITERATIONS:
        return "report"

    unsupported = [
        r for r in state["verification_results"]
        if not r.get("supported", True)
    ]
    if len(unsupported) > len(state["verification_results"]) / 2:
        logger.info("[Router] Too many unsupported findings — re-researching")
        return "research"

    return "report"
