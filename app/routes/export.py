# Routes for exporting failed rows and rejected records.

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.auth import AuthInfo, get_current_auth, authorize_mfi
from app.database import get_db
from app.services.export import export_rejected_rows
from app.services.ingest import get_batch
from app.services.report import get_validation_errors

router = APIRouter()


@router.get("/export/rejected/{batch_id}")
def export_rejected(
    batch_id: str,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> StreamingResponse:
    batch = get_batch(db, batch_id)
    authorize_mfi(batch.mfi_id, auth)
    errors = get_validation_errors(db, batch_id)
    csv_content = export_rejected_rows(errors)
    return StreamingResponse(
        iter([csv_content.encode("utf-8")]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename= rejected_{batch_id}.csv"},
    )
