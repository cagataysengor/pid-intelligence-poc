# P&ID Intelligence PoC

Proof of Concept for transforming P&ID-style engineering diagrams into structured knowledge graphs and simulation-ready model artifacts.

The project demonstrates a practical AI engineering pipeline:

```text
P&ID image
  -> YOLOv5 / OpenCV detection
  -> approximate line and connection inference
  -> NetworkX knowledge graph
  -> graph validation
  -> Pydantic simulation tool wrapper
  -> deterministic LangGraph review workflow
  -> simulation-ready JSON and optional adapter code
```

## Purpose

This PoC was built to mirror the core technical shape of an AI engineering role focused on converting complex engineering documentation into structured knowledge and simulation-ready model artifacts.

The goal is not to ship a production P&ID digitizer. It is to demonstrate the end-to-end architecture: computer vision ingestion, symbol and line detection, graph construction, validation, agent-style orchestration, and Pydantic tool wrapping. The implementation keeps Agentic RAG, OCR, Neo4j persistence, and LLM-backed review agents as explicit next steps so the current prototype stays focused and easy to evaluate.

## What It Shows

- FastAPI backend with async upload/analyze endpoint.
- Browser UI for image upload, real P&ID sample analysis, bounding boxes, graph view, JSON export, and code export.
- Optional pretrained YOLOv5 P&ID symbol detector from `ch-hristov/p-id-symbols`.
- OpenCV fallback detector using contour geometry and Hough line detection.
- NetworkX knowledge graph construction and transformation.
- Graph validation for orphan nodes, disconnected components, cycles, entrypoints, sinks, and low-confidence edges.
- Pydantic-validated simulation tool wrapper.
- Deterministic LangGraph supervisor/review workflow with self-healing suggestions.
- Dockerfile and docker-compose support.

## Quick Start

```bash
git clone https://github.com/cagataysengor/pid-intelligence-poc.git
cd pid-intelligence-poc
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Run the API and UI:

```bash
cd backend
../.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open:

```text
http://127.0.0.1:8000
```

Select `Sample 1`, `Sample 2`, or `Sample 3`, then click `Analyze`; or upload a clean PNG, JPG, WebP, BMP, or TIFF P&ID-like image.

## Demo Video

[Watch or download the PoC walkthrough](https://github.com/cagataysengor/pid-intelligence-poc/raw/main/docs/demo/pid-intelligence-poc-demo.mp4)

GitHub may not preview the MP4 inside the repository file viewer. The link above points to the raw video asset.

## Screenshots

![P&ID diagram analysis](docs/demo/diagram.png)

![Knowledge graph output](docs/demo/graph.png)

## Docker

```bash
docker-compose up --build
```

For newer Docker Compose installations:

```bash
docker compose up --build
```

## YOLOv5 P&ID Model

The optional pretrained P&ID symbol weights used by this PoC are attributed to:

- https://github.com/ch-hristov/p-id-symbols
- https://github.com/ch-hristov/p-id-symbols/blob/main/dataset.yaml

YOLOv5 runtime integration is based on:

- https://github.com/ultralytics/yolov5

The pretrained weights are not committed to this repository because of file size and ownership/licensing considerations. If the weights or YOLOv5 dependencies are unavailable, the PoC automatically falls back to OpenCV-based detection.

Setup:

```bash
mkdir -p models
git clone --depth 1 https://github.com/ultralytics/yolov5 models/yolov5
curl -L https://github.com/ch-hristov/p-id-symbols/raw/main/best.pt -o models/pid-symbols-yolov5-best.pt
source .venv/bin/activate
pip install -r requirements-yolo.txt
```

If the YOLO model or dependencies are unavailable, the system automatically falls back to OpenCV heuristics.

## API

Health:

```bash
curl http://127.0.0.1:8000/api/v1/health
```

Analyze:

```bash
curl -F "file=@/path/to/pid.png;type=image/png" http://127.0.0.1:8000/api/v1/analyze
```

The analyze response includes:

- `detected`: detected symbols, connections, image size, and detector source.
- `graph`: graph nodes, edges, entrypoints, sinks, and simulation-ready representation.
- `validation`: graph validation report.
- `simulation_tool_result`: Pydantic tool wrapper validation result.
- `simulation_code`: generated adapter code stub that validates the model contract.
- `agent_review`: LangGraph review verdict, issues, suggestions, and step trace.

## LangGraph Workflow

```text
supervisor
  -> graph_validator
  -> simulation_tool_judge
  -> code_judge
  -> self_healing
```

The current workflow is deterministic and does not call an external LLM. It is structured so LLM-as-judge, repair, or review agents can be plugged into the same state graph later.

## Project Layout

- `backend/app/api`: FastAPI routes.
- `backend/app/cv`: YOLO/OpenCV detection and line extraction.
- `backend/app/graph`: NetworkX graph construction and validation.
- `backend/app/agents`: LangGraph workflow.
- `backend/app/simulation`: simulation-ready adapter code and Pydantic tool wrapper.
- `backend/app/static`: browser UI.
- `models`: optional local YOLOv5 repo and weights.
- `tests`: focused backend tests.

## Tests

```bash
cd pid-intelligence-poc
source .venv/bin/activate
pytest -q
```

Current status:

```text
3 passed
```

## Scope Notes

This is an interview Proof of Concept, not a production P&ID digitization system. It demonstrates the architecture and integration points while keeping the hard domain problems explicit.

Implemented:

- Upload-to-graph-to-simulation artifact pipeline.
- Optional pretrained YOLOv5 detector.
- OpenCV shape/line fallback.
- NetworkX graph model.
- Deterministic LangGraph review workflow.
- Pydantic simulation tool wrapper.

Future work:

- Fine-tune YOLO/Detectron2 on target P&ID drawings.
- Add OCR for equipment tags such as `P-101`, `FT-201`, and `V-301`.
- Add robust pipe tracing with junctions, off-page connectors, reducers, tees, and elbows.
- Persist graph in Neo4j.
- Add Agentic RAG over technical specifications and datasheets to ground graph validation and model generation in retrieved engineering context.
- Add LLM-Wiki as a proposed extension from this PoC: an evolving engineering knowledge layer that organizes retrieved specs, tag standards, and datasheets before semantic validation or simulator generation.
- Add optional LLM-backed LangGraph review agents for semantic graph review, code repair, and human-readable engineering explanations.
- Connect generated model to a real simulation engine.
