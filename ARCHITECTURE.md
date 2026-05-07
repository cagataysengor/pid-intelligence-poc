# Architecture

## Pipeline

```text
Client Upload
  -> FastAPI /api/v1/analyze
  -> CV detector
      -> YOLOv5 if available
      -> OpenCV fallback otherwise
  -> OpenCV line detection
  -> NetworkX graph builder
  -> Graph validator
  -> Pydantic simulation tool wrapper
  -> Simulation code generator
  -> LangGraph judge workflow
  -> JSON response + browser visualization
```

## Key Modules

| Module | Responsibility |
|---|---|
| `app.cv.detector` | Hybrid detector orchestration and line connection extraction |
| `app.cv.yolo_detector` | Optional YOLOv5 model loading and class mapping |
| `app.graph.builder` | Detection result to NetworkX-style graph model |
| `app.graph.validator` | Topology and quality checks |
| `app.simulation.generator` | Python simulation stub generation |
| `app.simulation.tools` | Pydantic-validated simulation adapter wrapper |
| `app.agents.workflow` | LangGraph judge and self-healing workflow |
| `app.schemas` | Typed API contract |

## Data Contract

The main intermediate artifact is `GraphModel`:

```json
{
  "nodes": [
    {"id": "P-101", "label": "Pump", "kind": "pump"}
  ],
  "edges": [
    {"source": "P-101", "target": "V-101", "kind": "pipe"}
  ],
  "simulation_ready": {
    "components": [],
    "connections": [],
    "entrypoints": [],
    "sinks": []
  }
}
```

This can be exported to:

- UI graph rendering,
- Neo4j ingestion,
- Agentic RAG and proposed LLM-Wiki context,
- simulation code generation,
- validation and human review workflows.

## Extension Points

- Replace YOLOv5 with YOLOv8/YOLO11 or Detectron2 behind the same detector interface.
- Add OCR node before graph building.
- Persist `GraphModel` to Neo4j.
- Add Qdrant/Pinecone or wiki-style retrieval for datasheets and technical specs.
- Replace deterministic judge with LLM-backed LangGraph nodes.
- Swap `ProcessSystemTool` adapter stub with a real simulator adapter.
