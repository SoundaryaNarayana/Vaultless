# backend/app/main.py
from fastapi import FastAPI

from backend.app import api
from .logging_utils import setup_logging

logger = setup_logging()

app = FastAPI(
    title="Zero-Knowledge Storage POC (GCP + ADK)",
    version="1.0.0",
)

app.include_router(api.router)


@app.on_event("startup")
async def on_startup():
    logger.info(
        "app_startup",
        extra={"component": "fastapi", "service": "zks-backend"}
    )


@app.get("/")
def root():
    return {"message": "Zero-Knowledge Storage Backend Running"}
