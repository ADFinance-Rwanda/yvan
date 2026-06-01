# Main FastAPI application entrypoint

from typing import Dict

from fastapi import FastAPI

from app.database import Base, SessionLocal, engine
from app.routes import router as api_router
from app.services import initialise_default_mfi

app = FastAPI(title="ADFINANCE Data Ingestion API")
app.include_router(api_router)


@app.on_event("startup")
def startup_event() -> None:
    # Create database tables and seed a default MFI on startup.
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        initialise_default_mfi(db)


@app.get("/", response_model=Dict[str, str])
def root() -> Dict[str, str]:
    # Health check endpoint for the API.
    return {"status": "ok", "message": "ADFINANCE ingestion API is running"}
