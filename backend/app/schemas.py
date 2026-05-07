from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    version: str


class BoundingBox(BaseModel):
    x: int
    y: int
    width: int
    height: int


class DetectedElement(BaseModel):
    id: str
    label: str
    kind: str
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: BoundingBox


class DetectedConnection(BaseModel):
    source: str
    target: str
    kind: str = "pipe"
    confidence: float = Field(ge=0.0, le=1.0)


class DetectionResult(BaseModel):
    elements: list[DetectedElement]
    connections: list[DetectedConnection]
    image_width: int | None = None
    image_height: int | None = None
    detection_source: str = "opencv"


class GraphNode(BaseModel):
    id: str
    label: str
    kind: str


class GraphEdge(BaseModel):
    source: str
    target: str
    kind: str


class GraphModel(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    simulation_ready: dict


class GraphValidationReport(BaseModel):
    is_valid: bool
    orphan_nodes: list[str]
    disconnected_components: list[list[str]]
    cycles: list[list[str]]
    missing_entrypoints: bool
    missing_sinks: bool
    low_confidence_edges: list[str]
    warnings: list[str]


class SimulationToolResult(BaseModel):
    is_valid: bool
    component_count: int
    connection_count: int
    messages: list[str]


class SimulationRunResult(BaseModel):
    simulated: bool
    component_states: dict[str, dict[str, float | str]]
    connection_flows: list[dict[str, float | str]]
    messages: list[str]


class AgentStep(BaseModel):
    name: str
    status: str
    detail: str


class AgentReview(BaseModel):
    verdict: str
    issues: list[str]
    suggestions: list[str]
    steps: list[AgentStep] = []


class AnalyzeResponse(BaseModel):
    file_name: str
    detected: DetectionResult
    graph: GraphModel
    validation: GraphValidationReport
    simulation_tool_result: SimulationToolResult
    simulation_run: SimulationRunResult
    simulation_code: str
    agent_review: AgentReview
