# Route aggregation module to register all API routers.
from fastapi import APIRouter

from app.routes.batches import router as batches_router
from app.routes.changelog import router as changelog_router
from app.routes.export import router as export_router
from app.routes.mappings import router as mappings_router
from app.routes.records import router as records_router
from app.routes.risk import router as risk_router
from app.routes.summary import router as summary_router
from app.routes.upload import router as upload_router
from app.routes.validation import router as validation_router

router = APIRouter()
router.include_router(upload_router)
router.include_router(mappings_router)
router.include_router(records_router)
router.include_router(summary_router)
router.include_router(risk_router)
router.include_router(validation_router)
router.include_router(changelog_router)
router.include_router(export_router)
router.include_router(batches_router)
