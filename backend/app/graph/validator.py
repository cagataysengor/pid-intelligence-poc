import networkx as nx

from app.schemas import DetectionResult, GraphModel, GraphValidationReport


def validate_graph(graph_model: GraphModel, detection: DetectionResult) -> GraphValidationReport:
    graph = nx.DiGraph()
    graph.add_nodes_from(node.id for node in graph_model.nodes)
    graph.add_edges_from((edge.source, edge.target) for edge in graph_model.edges)

    orphan_nodes = [
        node_id for node_id in graph.nodes if graph.in_degree(node_id) == 0 and graph.out_degree(node_id) == 0
    ]
    weak_components = [sorted(component) for component in nx.weakly_connected_components(graph)]
    disconnected_components = weak_components if len(weak_components) > 1 else []
    cycles = [cycle for cycle in nx.simple_cycles(graph)]
    missing_entrypoints = not graph_model.simulation_ready.get("entrypoints")
    missing_sinks = not graph_model.simulation_ready.get("sinks")
    low_confidence_edges = [
        f"{connection.source}->{connection.target}"
        for connection in detection.connections
        if connection.confidence < 0.6
    ]

    warnings: list[str] = []
    if orphan_nodes:
        warnings.append("Some detected components are not connected to the process graph.")
    if disconnected_components:
        warnings.append("The graph has multiple disconnected process islands.")
    if cycles:
        warnings.append("Directed cycles were found; verify process flow direction.")
    if missing_entrypoints:
        warnings.append("No graph entrypoint was identified.")
    if missing_sinks:
        warnings.append("No graph sink was identified.")
    if low_confidence_edges:
        warnings.append("Some connections are low-confidence and should be reviewed.")

    return GraphValidationReport(
        is_valid=not warnings,
        orphan_nodes=orphan_nodes,
        disconnected_components=disconnected_components,
        cycles=cycles,
        missing_entrypoints=missing_entrypoints,
        missing_sinks=missing_sinks,
        low_confidence_edges=low_confidence_edges,
        warnings=warnings,
    )
