import networkx as nx

from app.schemas import DetectionResult, GraphEdge, GraphModel, GraphNode


def build_knowledge_graph(detection: DetectionResult) -> GraphModel:
    graph = nx.DiGraph()

    for element in detection.elements:
        graph.add_node(element.id, label=element.label, kind=element.kind)

    for connection in detection.connections:
        graph.add_edge(connection.source, connection.target, kind=connection.kind)

    nodes = [
        GraphNode(id=node_id, label=data["label"], kind=data["kind"])
        for node_id, data in graph.nodes(data=True)
    ]
    edges = [
        GraphEdge(source=source, target=target, kind=data["kind"])
        for source, target, data in graph.edges(data=True)
    ]

    simulation_ready = {
        "components": [node.model_dump() for node in nodes],
        "connections": [edge.model_dump() for edge in edges],
        "entrypoints": [node for node in graph.nodes if graph.in_degree(node) == 0],
        "sinks": [node for node in graph.nodes if graph.out_degree(node) == 0],
    }

    return GraphModel(nodes=nodes, edges=edges, simulation_ready=simulation_ready)

