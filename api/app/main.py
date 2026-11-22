"""Aplicação FastAPI: ``uv run uvicorn app.main:app --reload --app-dir api``."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.routers import attempts, auth, concepts, lab
from app.services.matrices import InputError

app = FastAPI(title="AlgeLab API", version="0.1.0")
app.include_router(auth.router)
app.include_router(concepts.router)
app.include_router(lab.router)
app.include_router(attempts.router)


@app.exception_handler(InputError)
async def input_error_handler(_: Request, exc: InputError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": str(exc)}
    )


@app.get("/health", tags=["infra"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
