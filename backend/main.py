import sys
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from backend.routers.predict import router as predict_router
from backend.routers.analytics import router as analytics_router
from backend.routers.apartments import router as apartments_router
from backend.models import load_ml_model

root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(root_dir))
sys.path.insert(0, str(root_dir / "backend"))

load_ml_model()
load_dotenv()

app = FastAPI(
    title="Krasnodar Real Estate Analytics",
    version="1.0",
    docs_url=None,
    redoc_url=None
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(predict_router, prefix="/api/v1", tags=["Аналитика"])
app.include_router(analytics_router, prefix="/api/v1", tags=["Аналитика"])
app.include_router(apartments_router, prefix="/api/v1", tags=["Объявления"])
