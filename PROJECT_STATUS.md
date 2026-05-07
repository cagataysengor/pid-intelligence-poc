# Project Status

## Summary

`P&ID Intelligence PoC` is a working Proof of Concept for converting P&ID-style images into structured graph and simulation artifacts.

The PoC is designed as a compact response to a role focused on LLMs, Knowledge Graphs, Computer Vision, FastAPI, Docker, LangGraph-style orchestration, and Pydantic tool wrapping for engineering-document understanding.

It is intended for technical interview discussion around:

- computer vision for engineering diagrams,
- knowledge graph construction,
- simulation-ready model generation,
- LangGraph-style agent orchestration,
- FastAPI backend design,
- Pydantic tool wrapping.

## Implemented

| Area | Status | Notes |
|---|---:|---|
| FastAPI backend | Done | `/api/v1/health` and `/api/v1/analyze` |
| Web UI | Done | Upload, samples, overlay, graph, JSON/code export |
| Docker | Done | `Dockerfile` and `docker-compose.yml` |
| YOLO detector | Done | Optional YOLOv5 `best.pt` integration |
| OpenCV fallback | Done | Contours and Hough line detection |
| Knowledge graph | Done | NetworkX directed graph |
| Graph validation | Done | Orphans, components, cycles, entrypoints/sinks |
| Simulation-ready JSON | Done | Intermediate structured model |
| Simulation code generation | Done | Python stub targeting `ProcessSystem.validate()` and `ProcessSystem.run()` |
| Pydantic simulation tool | Done | Validates component/connection payloads |
| LangGraph workflow | Done | Supervisor, validators, deterministic review, self-healing suggestions |
| Tests | Done | 3 focused tests passing |

## PoC-Level / Not Production Yet

| Area | Current State | Next Step |
|---|---|---|
| Object detection | Pretrained external YOLOv5 + fallback heuristics | Fine-tune on target P&ID dataset |
| OCR | Not implemented | Add tag extraction and symbol-tag association |
| Pipe tracing | Hough-line nearest-node approximation | Add junction-aware topology tracing |
| Simulation | Adapter contract and code stub | Integrate domain simulator such as Modelica, SimPy, or hydraulic solver if required |
| Agentic RAG | Planned extension | Retrieve specs/datasheets as grounding context for graph validation and model generation |
| LLM-Wiki | Proposed extension | Maintain an evolving engineering knowledge layer over retrieved specs, tag standards, and datasheets |
| Neo4j | Not implemented | Add graph persistence/export |
| LLM review agents | Planned extension | Add optional OpenAI/Anthropic/Gemini validation, review, and repair nodes |

## PoC Flow

1. Start backend.
2. Open `http://127.0.0.1:8000`.
3. Choose `Sample 1`, `Sample 2`, or `Sample 3`, or upload a PNG/JPG/WebP/BMP/TIFF image.
4. Click `Analyze`.
5. Inspect:
   - detector source,
   - bounding boxes,
   - detected elements,
   - knowledge graph,
   - validation report,
   - LangGraph agent trace,
   - simulation-ready JSON,
   - generated adapter code.

## Technical Talking Points

- Detector layer is pluggable: YOLOv5 first, OpenCV fallback.
- Graph model is intentionally explicit and serializable for Neo4j, RAG, or simulation systems.
- Validation separates detection from engineering correctness.
- Pydantic wrapper demonstrates how a third-party simulator could be exposed as an agent tool.
- LangGraph workflow is deterministic today but structured for LLM-as-judge, review, and self-healing extensions.
- Agentic RAG would retrieve datasheets, tag standards, and technical specs as grounding context for graph validation and model generation. LLM-Wiki is a candidate-proposed add-on: an evolving engineering knowledge layer that keeps that retrieved context navigable for agents and human reviewers. Both are intentionally kept out of the current PoC so the CV-to-graph pipeline stays easy to evaluate.

## Known Limitations

- Real industrial P&IDs are dense and require domain-specific fine-tuning.
- Current graph connections are approximate for complex routing.
- OCR and tag reconciliation are required for reliable engineering semantics.
- The generated Python code is an adapter stub, not a full physical process simulator.
- Large model files are ignored by git and should be downloaded during setup.
