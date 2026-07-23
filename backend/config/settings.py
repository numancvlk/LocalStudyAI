import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

load_dotenv(PROJECT_ROOT / ".env")

def _require(name: str) -> str:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        raise RuntimeError(f".env içinde zorunlu ayar eksik")
    return value.strip()


def _as_path(raw: str) -> Path:
    path = Path(raw)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path.resolve()

class Settings:

    def __init__(self) -> None:
        self.model_name: str = _require("MODEL_NAME")
        self.embedding_model_name: str = _require("EMBEDDING_MODEL_NAME")
        self.base_url: str = _require("BASE_URL")

        self.db_path: Path = _as_path(_require("DB_PATH"))
        self.db_path2: Path = _as_path(_require("DB_PATH2"))
        self.upload_folder: Path = _as_path(_require("UPLOAD_FOLDER"))

        self.chunk_size: int = int(_require("CHUNK_SIZE"))
        self.chunk_overlap: int = int(_require("CHUNK_OVERLAP"))
        self.top_k: int = int(_require("TOP_K"))
        self.embedding_batch_size: int = int(_require("EMBEDDING_BATCH_SIZE"))

        self.app_host: str = _require("APP_HOST")
        self.app_port: int = int(_require("APP_PORT"))

    def ensure_local_directories(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path2.mkdir(parents=True, exist_ok=True)
        self.upload_folder.mkdir(parents=True, exist_ok=True)

@lru_cache
def get_settings() -> Settings:
    return Settings()
