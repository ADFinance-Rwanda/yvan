# Routes for retrieving validation logs for uploaded batches.

from fastapi import APIRouter, Depends

from app.auth import AuthInfo, get_current_auth, authorize_mfi
from app.database import get_db
from app.schemas import ValidationLogResponse, ValidationEntryResponse
from app.services.ingest import get_batch
from app.services.report import get_validation_errors

router = APIRouter()


@router.get("/validation-log/{batch_id}", response_model=ValidationLogResponse)
def validation_log(
    batch_id: str,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> ValidationLogResponse:
    batch = get_batch(db, batch_id)
    authorize_mfi(batch.mfi_id, auth)
    errors = get_validation_errors(db, batch_id)
    return ValidationLogResponse(
        batch_id=batch_id,
        errors=[
            ValidationEntryResponse(
                row_number=error.row_number,
                field_name=error.field_name,
                error_code=error.error_code,
                error_message=error.error_message,
                raw_value=error.raw_value,
            )
            for error in errors
        ],
    )
