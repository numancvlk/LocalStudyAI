from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from backend.config.settings import get_settings
from backend.database import ensure_database
from backend.routers import chat, courses, documents, flashcards, quizzes, statistics, summaries

settings = get_settings()
settings.ensure_local_directories()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        ensure_database()
    except Exception as exc:
        raise RuntimeError(
            "başlatılamadı. "
            f"Dosya: {settings.db_path}. Detay: {exc}"
        ) from exc
    yield


app = FastAPI(
    title="Öğrenci Asistanı",
    lifespan=lifespan,
)

app.include_router(courses.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(flashcards.router)
app.include_router(quizzes.router)
app.include_router(summaries.router)
app.include_router(statistics.router)

_frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if _frontend_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(_frontend_dir), html=True), name="frontend")


def run() -> None:
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=True,
    )


if __name__ == "__main__":
    run()
