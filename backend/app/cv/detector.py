import math
from pathlib import Path

import cv2
import numpy as np

from app.core.config import settings
from app.schemas import BoundingBox, DetectedConnection, DetectedElement, DetectionResult
from app.cv.yolo_detector import detect_yolo_symbols

cv2.setNumThreads(1)


async def detect_pid_elements(image_path: Path) -> DetectionResult:
    return _detect_pid_elements_sync(image_path)


def _detect_pid_elements_sync(image_path: Path) -> DetectionResult:
    image = cv2.imread(str(image_path))
    if image is None:
        return _fallback_detection()

    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 220, 255, cv2.THRESH_BINARY_INV)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))

    elements = []
    detection_source = "opencv"
    if settings.pid_yolo_enabled:
        elements = detect_yolo_symbols(
            image_path=image_path,
            model_path=settings.pid_yolo_model_path,
            repo_path=settings.pid_yolo_repo_path,
            confidence=settings.pid_yolo_confidence,
        )
        if elements:
            detection_source = "yolov5"

    if not elements:
        elements = _detect_symbols(gray, binary)

    connections = _detect_connections(binary, elements)

    if not elements:
        return _fallback_detection(image_width=width, image_height=height)

    return DetectionResult(
        elements=elements,
        connections=connections,
        image_width=width,
        image_height=height,
        detection_source=detection_source,
    )


def _detect_symbols(gray: np.ndarray, binary: np.ndarray) -> list[DetectedElement]:
    candidates: list[tuple[str, BoundingBox, float]] = []
    candidates.extend(_detect_circles(gray))
    candidates.extend(_detect_polygons(binary))

    merged = _deduplicate_candidates(candidates)
    merged.sort(key=lambda item: (item[1].x, item[1].y))

    counters = {"pump": 100, "sensor": 100, "valve": 100, "tank": 100, "equipment": 100}
    elements: list[DetectedElement] = []
    for kind, bbox, confidence in merged:
        counters[kind] += 1
        element_id = _element_id(kind, counters[kind])
        elements.append(
            DetectedElement(
                id=element_id,
                label=_label_for_kind(kind),
                kind=kind,
                confidence=confidence,
                bbox=bbox,
            )
        )

    return elements


def _detect_circles(gray: np.ndarray) -> list[tuple[str, BoundingBox, float]]:
    _, binary = cv2.threshold(gray, 220, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    detected: list[tuple[str, BoundingBox, float]] = []
    for contour in contours:
        area = cv2.contourArea(contour)
        perimeter = cv2.arcLength(contour, True)
        if area < 1000 or perimeter <= 0:
            continue

        circularity = 4 * math.pi * area / (perimeter * perimeter)
        x, y, w, h = cv2.boundingRect(contour)
        if w > 115 or h > 115:
            continue

        aspect = w / max(h, 1)
        approx = cv2.approxPolyDP(contour, 0.02 * perimeter, True)
        if circularity < 0.7 or len(approx) < 8 or not 0.72 <= aspect <= 1.28:
            continue

        kind = "sensor" if y < gray.shape[0] * 0.38 else "pump"
        bbox = BoundingBox(x=int(x), y=int(y), width=int(w), height=int(h))
        detected.append((kind, bbox, 0.8))
    return detected


def _detect_polygons(binary: np.ndarray) -> list[tuple[str, BoundingBox, float]]:
    contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    detected: list[tuple[str, BoundingBox, float]] = []

    for contour in contours:
        area = cv2.contourArea(contour)
        if area < 900:
            continue

        x, y, w, h = cv2.boundingRect(contour)
        if w > binary.shape[1] * 0.75 or h > binary.shape[0] * 0.75:
            continue

        approx = cv2.approxPolyDP(contour, 0.035 * cv2.arcLength(contour, True), True)
        aspect = w / max(h, 1)
        bbox = BoundingBox(x=int(x), y=int(y), width=int(w), height=int(h))

        if len(approx) == 3:
            detected.append(("valve", bbox, 0.76))
        elif (
            y < binary.shape[0] * 0.38
            and 0.65 <= aspect <= 1.35
            and 45 < h <= 115
        ):
            detected.append(("sensor", bbox, 0.72))
        elif len(approx) >= 4 and 0.45 <= aspect <= 1.35 and h > 70:
            detected.append(("tank", bbox, 0.78))

    return detected


def _detect_connections(
    binary: np.ndarray, elements: list[DetectedElement]
) -> list[DetectedConnection]:
    if len(elements) < 2:
        return []

    lines = cv2.HoughLinesP(
        binary,
        rho=1,
        theta=np.pi / 180,
        threshold=50,
        minLineLength=45,
        maxLineGap=12,
    )
    if lines is None:
        return _left_to_right_connections(elements)

    seen: set[tuple[str, str, str]] = set()
    connections: list[DetectedConnection] = []
    for line in lines[:, 0]:
        x1, y1, x2, y2 = [int(value) for value in line]
        length = math.dist((x1, y1), (x2, y2))
        if length < 45:
            continue

        source = _nearest_element((x1, y1), elements)
        target = _nearest_element((x2, y2), elements)
        if source is None or target is None or source.id == target.id:
            continue

        source_id, target_id = _order_connection(source, target)
        kind = "signal" if source.kind == "sensor" or target.kind == "sensor" else "pipe"
        key = (source_id, target_id, kind)
        if key in seen:
            continue
        seen.add(key)
        connections.append(
            DetectedConnection(
                source=source_id,
                target=target_id,
                kind=kind,
                confidence=0.68,
            )
        )

    return connections or _left_to_right_connections(elements)


def _nearest_element(
    point: tuple[int, int], elements: list[DetectedElement]
) -> DetectedElement | None:
    ranked = sorted(
        elements,
        key=lambda element: math.dist(point, _bbox_center(element.bbox)),
    )
    return ranked[0] if ranked else None


def _left_to_right_connections(elements: list[DetectedElement]) -> list[DetectedConnection]:
    ordered = sorted(elements, key=lambda element: element.bbox.x)
    connections: list[DetectedConnection] = []
    for source, target in zip(ordered, ordered[1:]):
        kind = "signal" if source.kind == "sensor" or target.kind == "sensor" else "pipe"
        connections.append(
            DetectedConnection(
                source=source.id,
                target=target.id,
                kind=kind,
                confidence=0.55,
            )
        )
    return connections


def _order_connection(
    source: DetectedElement, target: DetectedElement
) -> tuple[str, str]:
    if source.kind == "sensor":
        return source.id, target.id
    if target.kind == "sensor":
        return target.id, source.id
    if source.bbox.x <= target.bbox.x:
        return source.id, target.id
    return target.id, source.id


def _deduplicate_candidates(
    candidates: list[tuple[str, BoundingBox, float]]
) -> list[tuple[str, BoundingBox, float]]:
    kept: list[tuple[str, BoundingBox, float]] = []
    for candidate in sorted(candidates, key=lambda item: item[2], reverse=True):
        _, bbox, _ = candidate
        if any(_iou(bbox, existing[1]) > 0.25 for existing in kept):
            continue
        kept.append(candidate)
    return kept


def _iou(a: BoundingBox, b: BoundingBox) -> float:
    ax2 = a.x + a.width
    ay2 = a.y + a.height
    bx2 = b.x + b.width
    by2 = b.y + b.height
    x_left = max(a.x, b.x)
    y_top = max(a.y, b.y)
    x_right = min(ax2, bx2)
    y_bottom = min(ay2, by2)
    if x_right <= x_left or y_bottom <= y_top:
        return 0.0
    intersection = (x_right - x_left) * (y_bottom - y_top)
    union = a.width * a.height + b.width * b.height - intersection
    return intersection / max(union, 1)


def _bbox_center(bbox: BoundingBox) -> tuple[float, float]:
    return bbox.x + bbox.width / 2, bbox.y + bbox.height / 2


def _element_id(kind: str, number: int) -> str:
    prefixes = {
        "pump": "P",
        "sensor": "FT",
        "valve": "V",
        "tank": "T",
        "equipment": "E",
    }
    return f"{prefixes.get(kind, 'E')}-{number}"


def _label_for_kind(kind: str) -> str:
    labels = {
        "pump": "Detected Pump",
        "sensor": "Detected Sensor",
        "valve": "Detected Valve",
        "tank": "Detected Tank",
        "equipment": "Detected Equipment",
    }
    return labels.get(kind, "Detected Equipment")


def _fallback_detection(
    image_width: int | None = None, image_height: int | None = None
) -> DetectionResult:
    """Fallback keeps non-raster uploads usable while the MVP focuses on OpenCV."""

    elements = [
        DetectedElement(
            id="P-101",
            label="Feed Pump",
            kind="pump",
            confidence=0.92,
            bbox=BoundingBox(x=90, y=150, width=80, height=60),
        ),
        DetectedElement(
            id="V-101",
            label="Control Valve",
            kind="valve",
            confidence=0.88,
            bbox=BoundingBox(x=260, y=160, width=60, height=45),
        ),
        DetectedElement(
            id="T-101",
            label="Storage Tank",
            kind="tank",
            confidence=0.9,
            bbox=BoundingBox(x=430, y=120, width=100, height=120),
        ),
        DetectedElement(
            id="FT-101",
            label="Flow Transmitter",
            kind="sensor",
            confidence=0.84,
            bbox=BoundingBox(x=330, y=85, width=55, height=55),
        ),
    ]

    connections = [
        DetectedConnection(source="P-101", target="V-101", confidence=0.86),
        DetectedConnection(source="V-101", target="T-101", confidence=0.89),
        DetectedConnection(source="FT-101", target="V-101", kind="signal", confidence=0.78),
    ]

    return DetectionResult(
        elements=elements,
        connections=connections,
        image_width=image_width,
        image_height=image_height,
        detection_source="fallback",
    )
