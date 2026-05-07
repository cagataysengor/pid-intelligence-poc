import pytest

from app.agents.workflow import run_simulation_agent
from app.graph.validator import validate_graph
from app.schemas import DetectionResult, GraphEdge, GraphModel, GraphNode
from app.simulation.generator import generate_simulation_code
from app.simulation.tools import run_graph_simulation, validate_graph_with_simulation_tool


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_validation_tool_and_langgraph_agent_pass() -> None:
    graph = GraphModel(
        nodes=[
            GraphNode(id="P-101", label="Pump", kind="pump"),
            GraphNode(id="V-101", label="Valve", kind="valve"),
        ],
        edges=[GraphEdge(source="P-101", target="V-101", kind="pipe")],
        simulation_ready={
            "components": [
                {"id": "P-101", "label": "Pump", "kind": "pump"},
                {"id": "V-101", "label": "Valve", "kind": "valve"},
            ],
            "connections": [{"source": "P-101", "target": "V-101", "kind": "pipe"}],
            "entrypoints": ["P-101"],
            "sinks": ["V-101"],
        },
    )
    detection = DetectionResult(elements=[], connections=[])

    validation = validate_graph(graph, detection)
    tool_result = validate_graph_with_simulation_tool(graph)
    simulation_run = run_graph_simulation(graph)
    code = generate_simulation_code(graph)
    review = await run_simulation_agent(graph, validation, code, tool_result)

    assert validation.is_valid
    assert tool_result.is_valid
    assert simulation_run.simulated
    assert simulation_run.connection_flows[0]["flow"] == 100.0
    assert "model.run" in code
    assert review.verdict == "pass"
    assert [step.name for step in review.steps] == [
        "supervisor",
        "graph_validator",
        "simulation_tool_judge",
        "code_judge",
        "self_healing",
    ]
