from functools import lru_cache
from pathlib import Path
from typing import Any

from app.schemas import BoundingBox, DetectedElement

PID_SYMBOL_NAMES = {
    0: "Not_used",
    1: "Gate_Valve",
    2: "Ball_Valve",
    3: "Globe_valve_NO",
    4: "Gate_valve_NO",
    5: "Globe_valve_NO",
    6: "Butterfly_valve",
    7: "Plug_valve",
    8: "Check_valve",
    9: "Diaphragm_valve",
    10: "Needle_valve",
    11: "Half_Filled_Gate_Valve",
    12: "Gate_Valve_NC",
    13: "Globle_valve_NC",
    14: "Control_Valve",
    15: "Rotary_Valve",
    16: "Ball_valve_NC",
    17: "Paddle_blind",
    18: "Spectacle_blind_Closed",
    19: "Spectacle_blind_Open",
    20: "Reducer",
    21: "Flange_or_Nozzle",
    22: "Rupture_disk",
    23: "Pipe_Insulation_or_Tracing",
    24: "Flow_Arrow",
    25: "sight_glass",
    26: "Instrument_Field",
    27: "Instrument_Field",
    28: "Instrument_Panel",
    29: "Instrument_Aux_Panel",
    30: "box",
    31: "Instrument_Panel",
    32: "box",
}


def detect_yolo_symbols(
    image_path: Path,
    model_path: Path,
    repo_path: Path,
    confidence: float,
) -> list[DetectedElement]:
    if not model_path.exists() or model_path.stat().st_size < 1_000_000:
        return []

    model = _load_model(str(model_path), str(repo_path))
    if model is None:
        return []

    try:
        model.conf = confidence
        results = model(str(image_path))
        detections = results.xyxy[0].detach().cpu().tolist()
        names = results.names if hasattr(results, "names") else model.names
    except Exception:
        return []

    counters: dict[str, int] = {}
    elements: list[DetectedElement] = []
    for x1, y1, x2, y2, score, class_id in detections:
        class_name = _class_name(names, int(class_id))
        kind = _map_yolo_class_to_kind(class_name)
        if kind is None:
            continue

        counters[kind] = counters.get(kind, 100) + 1
        elements.append(
            DetectedElement(
                id=f"{_prefix_for_kind(kind)}-{counters[kind]}",
                label=class_name.replace("_", " "),
                kind=kind,
                confidence=float(score),
                bbox=BoundingBox(
                    x=max(int(x1), 0),
                    y=max(int(y1), 0),
                    width=max(int(x2 - x1), 1),
                    height=max(int(y2 - y1), 1),
                ),
            )
        )

    return elements


@lru_cache(maxsize=1)
def _load_model(model_path: str, repo_path: str) -> Any | None:
    try:
        import torch
    except Exception:
        return None

    try:
        if Path(repo_path).exists():
            return torch.hub.load(
                repo_path,
                "custom",
                path=model_path,
                source="local",
                trust_repo=True,
            )
        return torch.hub.load(
            "ultralytics/yolov5",
            "custom",
            path=model_path,
            trust_repo=True,
        )
    except Exception:
        return None


def _class_name(names: Any, class_id: int) -> str:
    if isinstance(names, dict):
        value = str(names.get(class_id, class_id))
        return PID_SYMBOL_NAMES.get(class_id, value) if value == str(class_id) else value
    if isinstance(names, list) and 0 <= class_id < len(names):
        value = str(names[class_id])
        return PID_SYMBOL_NAMES.get(class_id, value) if value == str(class_id) else value
    return PID_SYMBOL_NAMES.get(class_id, str(class_id))


def _map_yolo_class_to_kind(class_name: str) -> str | None:
    normalized = class_name.lower().replace(" ", "_")
    if normalized in {"not_used", "box"}:
        return None
    if "valve" in normalized:
        return "valve"
    if "instrument" in normalized:
        return "sensor"
    if "arrow" in normalized:
        return "flow_arrow"
    if any(token in normalized for token in ("flange", "nozzle", "reducer", "rupture", "sight")):
        return "fitting"
    if any(token in normalized for token in ("blind", "insulation", "tracing")):
        return "equipment"
    return "symbol"


def _prefix_for_kind(kind: str) -> str:
    prefixes = {
        "valve": "V",
        "sensor": "I",
        "flow_arrow": "FA",
        "fitting": "F",
        "equipment": "E",
        "symbol": "S",
    }
    return prefixes.get(kind, "S")
