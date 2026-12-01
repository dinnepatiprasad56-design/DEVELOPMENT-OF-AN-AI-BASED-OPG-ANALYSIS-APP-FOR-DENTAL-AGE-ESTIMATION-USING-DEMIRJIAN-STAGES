"""Unified FastAPI application entry point serving both Android and Web clients."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.ai.stage_classifier import DemirjianClassifierRegistry
from app.api import analysis, auth, history, patients, reports, uploads
from app.config import get_settings
from app.firebase import get_firebase_status, initialize_firebase

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_firebase()
    yield


app = FastAPI(
    title=settings.app_name,
    description=(
        "Single centralized FastAPI backend for the AI-Based OPG Analysis App "
        "for Dental Age Estimation Using Demirjian Stages (Android + Web)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex if settings.environment == "development" else None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def allow_private_network_cors(request: Request, call_next):
    """Ensure Chromium/Brave Private Network Access preflights succeed on localhost/LAN dev origins."""
    response = await call_next(request)
    if request.headers.get("access-control-request-private-network") == "true":
        response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response

app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(uploads.router)
app.include_router(analysis.router)
app.include_router(history.router)
app.include_router(reports.router)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.environment,
    }


@app.get("/health/ready", tags=["Health"])
async def readiness_check():
    fb_status = get_firebase_status()
    model_info = DemirjianClassifierRegistry().metadata
    ready = bool(fb_status.get("initialized") and fb_status.get("firestoreConnected"))
    return {
        "status": "ready" if ready else "degraded",
        "firebase": fb_status,
        "aiModel": {
            "trainingStatus": model_info.get("trainingStatus"),
            "classifierWeightsPresent": model_info.get("classifierWeightsPresent"),
            "detectorWeightsPresent": model_info.get("detectorWeightsPresent"),
        },
    }
