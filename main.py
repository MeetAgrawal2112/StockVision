import os
import sys
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Load environment variables
load_dotenv(PROJECT_ROOT / ".env")

from predictor.views import router as predictor_router
from predictor import inference

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("stockvision")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("StockVision FastAPI initializing: verifying ML artifacts...")
    try:
        inference.load_artifacts()
        logger.info("ML artifacts ensemble models and preprocessing scaler verified.")
    except Exception as exc:
        logger.warning("Could not pre-load ML artifacts during startup: %s", exc)
    yield
    logger.info("StockVision FastAPI service shutting down.")


app = FastAPI(
    title="StockVision API",
    description="High-performance FastAPI Backend for StockVision: LSTM Ensemble Price Prediction & Sentiment Analysis",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Middleware Configuration
raw_origins = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
origins = [o.strip() for o in raw_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"success": False, "error": "Invalid request payload."},
    )


# Include predictor API routes
app.include_router(predictor_router)


@app.get("/", tags=["Model & System"], summary="API metadata and endpoint catalog")
def root():
    return {
        "name": "StockVision API",
        "framework": "FastAPI",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": [
            "/predict/",
            "/history/",
            "/predictions/",
            "/compare/",
            "/metrics/",
            "/health/",
        ],
    }


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host=host, port=port, reload=True)
