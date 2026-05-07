from pathlib import Path
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    app_name: str = "P&ID Intelligence PoC"
    app_version: str = "0.1.0"
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    upload_dir: Path = PROJECT_ROOT / "data/uploads"
    pid_yolo_enabled: bool = True
    pid_yolo_model_path: Path = PROJECT_ROOT / "models/pid-symbols-yolov5-best.pt"
    pid_yolo_repo_path: Path = PROJECT_ROOT / "models/yolov5"
    pid_yolo_confidence: float = 0.25

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    def model_post_init(self, __context: Any) -> None:
        self.upload_dir = _project_path(self.upload_dir)
        self.pid_yolo_model_path = _project_path(self.pid_yolo_model_path)
        self.pid_yolo_repo_path = _project_path(self.pid_yolo_repo_path)


def _project_path(path: Path) -> Path:
    return path if path.is_absolute() else PROJECT_ROOT / path


settings = Settings()
