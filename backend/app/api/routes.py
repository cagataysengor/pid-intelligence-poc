from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.agents.workflow import run_simulation_agent
from app.core.config import settings
from app.cv.detector import detect_pid_elements
from app.graph.builder import build_knowledge_graph
from app.graph.validator import validate_graph
from app.schemas import AnalyzeResponse, HealthResponse
from app.simulation.generator import generate_simulation_code
from app.simulation.tools import run_graph_simulation, validate_graph_with_simulation_tool

router = APIRouter()
SUPPORTED_IMAGE_TYPES = {
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/bmp",
    "image/tiff",
}


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", version=settings.app_version)


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_pid(file: UploadFile = File(...)) -> AnalyzeResponse:
    if file.content_type not in SUPPORTED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Please upload a PNG, JPG, WebP, BMP, or TIFF image.",
        )

    suffix = Path(file.filename or "diagram.png").suffix or ".png"
    upload_path = settings.upload_dir / f"{uuid4().hex}{suffix}"
    upload_path.parent.mkdir(parents=True, exist_ok=True)

    content = await file.read()
    upload_path.write_bytes(content)

    detected = await detect_pid_elements(upload_path)
    graph_model = build_knowledge_graph(detected)
    validation = validate_graph(graph_model, detected)
    simulation_tool_result = validate_graph_with_simulation_tool(graph_model)
    simulation_run = run_graph_simulation(graph_model)
    simulation_code = generate_simulation_code(graph_model)
    agent_review = await run_simulation_agent(
        graph_model,
        validation,
        simulation_code,
        simulation_tool_result,
    )

    return AnalyzeResponse(
        file_name=file.filename or upload_path.name,
        detected=detected,
        graph=graph_model,
        validation=validation,
        simulation_tool_result=simulation_tool_result,
        simulation_run=simulation_run,
        simulation_code=simulation_code,
        agent_review=agent_review,
    )
