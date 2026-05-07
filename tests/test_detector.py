from pathlib import Path

import cv2
import numpy as np
import pytest

from app.core.config import settings
from app.cv.detector import detect_pid_elements


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_detector_extracts_symbols_and_connections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "pid_yolo_enabled", False)
    image = np.full((430, 900, 3), 255, np.uint8)
    color = (20, 32, 42)

    cv2.circle(image, (170, 220), 46, color, 4)
    cv2.line(image, (216, 220), (350, 220), color, 4)
    valve = np.array([[350, 186], [420, 220], [350, 254]], np.int32)
    cv2.polylines(image, [valve], True, color, 4)
    cv2.line(image, (420, 220), (580, 220), color, 4)
    cv2.rectangle(image, (580, 128), (720, 312), color, 4)

    image_path = tmp_path / "pid.png"
    cv2.imwrite(str(image_path), image)

    result = await detect_pid_elements(image_path)

    assert result.image_width == 900
    assert result.image_height == 430
    assert len(result.elements) >= 3
    assert len(result.connections) >= 1
    assert {"pump", "valve"} <= {element.kind for element in result.elements}
