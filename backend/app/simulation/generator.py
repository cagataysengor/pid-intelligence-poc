from app.schemas import GraphModel


def generate_simulation_code(graph: GraphModel) -> str:
    lines = [
        "from simulation_runtime import ProcessSystem",
        "",
        "model = ProcessSystem()",
    ]

    for node in graph.nodes:
        lines.append(
            f'model.add_component(id="{node.id}", kind="{node.kind}", label="{node.label}")'
        )

    for edge in graph.edges:
        lines.append(
            f'model.connect(source="{edge.source}", target="{edge.target}", kind="{edge.kind}")'
        )

    lines.append("")
    lines.append("result = model.validate()")
    lines.append("simulation = model.run(initial_flow=100.0)")
    return "\n".join(lines)
