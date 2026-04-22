from dataclasses import dataclass, field
from pathlib import Path
import tempfile


@dataclass(frozen=True)
class Settings:
    cors_origins: list[str] = field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ]
    )
    upload_workspace_root: Path = field(
        default_factory=lambda: Path(tempfile.gettempdir()) / "canlytics_uploads"
    )


settings = Settings()
