from typing import TypedDict

from langgraph.graph import END, StateGraph

from app.schemas import (
    AgentReview,
    AgentStep,
    GraphModel,
    GraphValidationReport,
    SimulationToolResult,
)


class AgentState(TypedDict):
    graph: GraphModel
    validation: GraphValidationReport
    simulation_code: str
    simulation_tool_result: SimulationToolResult
    issues: list[str]
    suggestions: list[str]
    steps: list[AgentStep]


async def run_simulation_agent(
    graph: GraphModel,
    validation: GraphValidationReport,
    simulation_code: str,
    simulation_tool_result: SimulationToolResult,
) -> AgentReview:
    workflow = StateGraph(AgentState)
    workflow.add_node("supervisor", _supervisor_node)
    workflow.add_node("graph_validator", _graph_validator_node)
    workflow.add_node("simulation_tool_judge", _simulation_tool_judge_node)
    workflow.add_node("code_judge", _code_judge_node)
    workflow.add_node("self_healing", _self_healing_node)

    workflow.set_entry_point("supervisor")
    workflow.add_edge("supervisor", "graph_validator")
    workflow.add_edge("graph_validator", "simulation_tool_judge")
    workflow.add_edge("simulation_tool_judge", "code_judge")
    workflow.add_edge("code_judge", "self_healing")
    workflow.add_edge("self_healing", END)

    compiled = workflow.compile()
    final_state = compiled.invoke(
        {
            "graph": graph,
            "validation": validation,
            "simulation_code": simulation_code,
            "simulation_tool_result": simulation_tool_result,
            "issues": [],
            "suggestions": [],
            "steps": [],
        }
    )

    issues = final_state["issues"]
    return AgentReview(
        verdict="pass" if not issues else "needs_revision",
        issues=issues,
        suggestions=final_state["suggestions"],
        steps=final_state["steps"],
    )


def _supervisor_node(state: AgentState) -> AgentState:
    state["steps"].append(
        AgentStep(
            name="supervisor",
            status="pass",
            detail="Routed graph, simulation tool, and code checks.",
        )
    )
    return state


def _graph_validator_node(state: AgentState) -> AgentState:
    validation = state["validation"]
    if validation.warnings:
        state["issues"].extend(validation.warnings)
        status = "needs_review"
        detail = "; ".join(validation.warnings)
    else:
        status = "pass"
        detail = "Graph topology checks passed."

    state["steps"].append(AgentStep(name="graph_validator", status=status, detail=detail))
    return state


def _simulation_tool_judge_node(state: AgentState) -> AgentState:
    tool_result = state["simulation_tool_result"]
    if not tool_result.is_valid:
        state["issues"].extend(tool_result.messages)
        status = "needs_review"
    else:
        status = "pass"

    state["steps"].append(
        AgentStep(
            name="simulation_tool_judge",
            status=status,
            detail="; ".join(tool_result.messages),
        )
    )
    return state


def _code_judge_node(state: AgentState) -> AgentState:
    issues: list[str] = []
    simulation_code = state["simulation_code"]

    if not state["graph"].nodes:
        issues.append("Graph has no components.")
    if not state["graph"].edges:
        issues.append("Graph has no connections.")
    if "ProcessSystem" not in simulation_code:
        issues.append("Simulation code does not instantiate ProcessSystem.")
    if "model.validate()" not in simulation_code:
        issues.append("Simulation code does not validate the model.")
    if "model.run(" not in simulation_code:
        issues.append("Simulation code does not run the model.")

    state["issues"].extend(issues)
    state["steps"].append(
        AgentStep(
            name="code_judge",
            status="pass" if not issues else "needs_review",
            detail="Simulation code checks passed." if not issues else "; ".join(issues),
        )
    )
    return state


def _self_healing_node(state: AgentState) -> AgentState:
    suggestions: list[str] = []

    validation = state["validation"]
    if validation.orphan_nodes:
        suggestions.append("Review orphan nodes and add or remove missing pipe connections.")
    if validation.disconnected_components:
        suggestions.append("Merge disconnected process islands or mark off-page connectors explicitly.")
    if validation.cycles:
        suggestions.append("Use flow arrows or OCR tags to disambiguate directed process flow.")
    if validation.low_confidence_edges:
        suggestions.append("Ask a reviewer to confirm low-confidence pipe/signal edges.")
    if not state["issues"]:
        suggestions.append("Ready for next step: fine-tune YOLO on target P&ID styles.")

    state["suggestions"].extend(suggestions)
    state["steps"].append(
        AgentStep(
            name="self_healing",
            status="pass",
            detail="Generated corrective suggestions from validation findings.",
        )
    )
    return state
