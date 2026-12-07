"""Start with python -m pitchiq.api.main (loopback by default)."""

import logging
from contextlib import asynccontextmanager

import sqlalchemy as sa
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from pitchiq.api.config import APISettings
from pitchiq.api.database import create_api_engine
from pitchiq.api.routers import router


class Health(BaseModel):
    status: str


def create_app(engine=None):
    settings = APISettings.from_env()

    @asynccontextmanager
    async def lifespan(app):
        app.state.engine = engine if engine is not None else create_api_engine()
        yield
        if engine is None:
            app.state.engine.dispose()

    app = FastAPI(title="MatchForge Analytics", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET"],
        allow_headers=["Accept", "Content-Type"],
    )
    app.include_router(router)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, error: SQLAlchemyError):
        logging.getLogger("pitchiq.api").error("Database request failed: %s", type(error).__name__)
        return JSONResponse(status_code=503, content={"detail": "Database unavailable"})

    @app.get("/health", response_model=Health, tags=["System"])
    def health(request: Request):
        with request.app.state.engine.connect() as conn:
            conn.execute(sa.text("SELECT 1"))
        return {"status": "ok"}

    return app


app = create_app()


def main():
    import uvicorn

    settings = APISettings.from_env()
    uvicorn.run("pitchiq.api.main:app", host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
