from pydantic import BaseModel, Field

from app.schemas import GraphModel, SimulationRunResult, SimulationToolResult


class AddComponentInput(BaseModel):
    id: str
    kind: str
    label: str
    parameters: dict[str, float | str] = Field(default_factory=dict)


class ConnectComponentsInput(BaseModel):
    source: str
    target: str
    kind: str = "pipe"


class ValidateSystemInput(BaseModel):
    components: list[AddComponentInput] = Field(default_factory=list)
    connections: list[ConnectComponentsInput] = Field(default_factory=list)


class ProcessSystemTool:
    """Pydantic-validated stand-in for a third-party simulation library wrapper."""

    def validate(self, payload: ValidateSystemInput) -> SimulationToolResult:
        component_ids = {component.id for component in payload.components}
        messages: list[str] = []

        for connection in payload.connections:
            if connection.source not in component_ids:
                messages.append(f"Missing source component: {connection.source}")
            if connection.target not in component_ids:
                messages.append(f"Missing target component: {connection.target}")

        if not payload.components:
            messages.append("No components were provided.")
        if not payload.connections:
            messages.append("No connections were provided.")

        if not messages:
            messages.append("Simulation tool schema validation passed.")

        return SimulationToolResult(
            is_valid=all(message == "Simulation tool schema validation passed." for message in messages),
            component_count=len(payload.components),
            connection_count=len(payload.connections),
            messages=messages,
        )

    def run(self, payload: ValidateSystemInput, initial_flow: float = 100.0) -> SimulationRunResult:
        validation = self.validate(payload)
        if not validation.is_valid:
            return SimulationRunResult(
                simulated=False,
                component_states={},
                connection_flows=[],
                messages=validation.messages,
            )

        components = {component.id: component for component in payload.components}
        outgoing: dict[str, list[ConnectComponentsInput]] = {}
        incoming_count = {component.id: 0 for component in payload.components}
        for connection in payload.connections:
            outgoing.setdefault(connection.source, []).append(connection)
            incoming_count[connection.target] = incoming_count.get(connection.target, 0) + 1

        entrypoints = [component_id for component_id, count in incoming_count.items() if count == 0]
        flows = {component_id: 0.0 for component_id in components}
        for component_id in entrypoints:
            flows[component_id] = initial_flow

        component_states: dict[str, dict[str, float | str]] = {}
        connection_flows: list[dict[str, float | str]] = []
        queue = list(entrypoints)
        visited_edges: set[tuple[str, str]] = set()

        while queue:
            component_id = queue.pop(0)
            component = components[component_id]
            flow_in = flows.get(component_id, 0.0)
            flow_out = _apply_component_behavior(component.kind, flow_in)
            component_states[component_id] = {
                "kind": component.kind,
                "flow_in": round(flow_in, 3),
                "flow_out": round(flow_out, 3),
                "level_delta": round(flow_in, 3) if component.kind == "tank" else 0.0,
            }

            downstream = outgoing.get(component_id, [])
            if not downstream:
                continue

            split_flow = flow_out / len(downstream)
            for connection in downstream:
                edge_key = (connection.source, connection.target)
                if edge_key in visited_edges:
                    continue
                visited_edges.add(edge_key)
                flows[connection.target] = flows.get(connection.target, 0.0) + split_flow
                connection_flows.append(
                    {
                        "source": connection.source,
                        "target": connection.target,
                        "kind": connection.kind,
                        "flow": round(split_flow, 3),
                    }
                )
                queue.append(connection.target)

        return SimulationRunResult(
            simulated=True,
            component_states=component_states,
            connection_flows=connection_flows,
            messages=["Flow propagation simulation completed."],
        )


def validate_graph_with_simulation_tool(graph: GraphModel) -> SimulationToolResult:
    return ProcessSystemTool().validate(_graph_to_tool_input(graph))


def run_graph_simulation(graph: GraphModel, initial_flow: float = 100.0) -> SimulationRunResult:
    return ProcessSystemTool().run(_graph_to_tool_input(graph), initial_flow=initial_flow)


def _graph_to_tool_input(graph: GraphModel) -> ValidateSystemInput:
    payload = ValidateSystemInput(
        components=[
            AddComponentInput(
                id=node.id,
                kind=node.kind,
                label=node.label,
                parameters=_default_parameters(node.kind),
            )
            for node in graph.nodes
        ],
        connections=[
            ConnectComponentsInput(source=edge.source, target=edge.target, kind=edge.kind)
            for edge in graph.edges
        ],
    )
    return payload


def _apply_component_behavior(kind: str, flow_in: float) -> float:
    normalized = kind.lower()
    if normalized == "pump":
        return max(flow_in, 100.0)
    if normalized == "valve":
        return flow_in * 0.7
    if normalized in {"sensor", "flow_arrow", "fitting", "equipment", "symbol"}:
        return flow_in
    if normalized == "tank":
        return 0.0
    return flow_in


def _default_parameters(kind: str) -> dict[str, float | str]:
    normalized = kind.lower()
    if normalized == "pump":
        return {"rated_flow": 100.0}
    if normalized == "valve":
        return {"position": 0.7}
    if normalized == "tank":
        return {"initial_level": 50.0}
    if normalized == "sensor":
        return {"measures": "flow"}
    return {}
