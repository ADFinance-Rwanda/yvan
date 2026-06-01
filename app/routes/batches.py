# Routes for querying batch metadata and listing upload batches.

from typing import Optional

from fastapi import APIRouter, Depends

from app.auth import AuthInfo, get_current_auth
from app.database import get_db
from app.schemas import BatchesResponse, BatchMetadataResponse
from app.services.report import get_batches

router = APIRouter()


@router.get("/batches", response_model=BatchesResponse)
def list_batches(
    mfi_id: Optional[str] = None,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> BatchesResponse:
    if auth.role == "mfi_user":
        mfi_id = auth.mfi_id
    batches = get_batches(db, mfi_id)
    return BatchesResponse(
        batches=[
            BatchMetadataResponse(
                batch_id=batch.id,
                mfi_id=batch.mfi_id,
                filename=batch.filename,
                uploaded_at=batch.uploaded_at,
                uploaded_by=batch.uploaded_by,
                status=batch.status,
                total_records=batch.total_records,
                inserted_count=batch.inserted_count,
                updated_count=batch.updated_count,
                skipped_count=batch.skipped_count,
                invalid_count=batch.invalid_count,
            )
            for batch in batches
        ]
    )
