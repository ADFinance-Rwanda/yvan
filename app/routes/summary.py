# Routes for batch summary and processing results.

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException

from app.auth import AuthInfo, get_current_auth
from app.database import get_db
from app.schemas import BatchSummaryResponse
from app.services.process import build_summary
from app.services.report import get_batches
from app.services.ingest import get_batch

router = APIRouter()


@router.get("/summary", response_model=List[BatchSummaryResponse])
def get_summary(
    mfi_id: Optional[str] = None,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> List[BatchSummaryResponse]:
    if auth.role == "mfi_user":
        mfi_id = auth.mfi_id
    batches = get_batches(db, mfi_id)
    return [BatchSummaryResponse(**build_summary(db, batch)) for batch in batches]


@router.get("/summary/{batch_id}", response_model=BatchSummaryResponse)
def get_summary_batch(
    batch_id: str,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> BatchSummaryResponse:
    batch = get_batch(db, batch_id)
    if auth.role == "mfi_user" and auth.mfi_id != batch.mfi_id:
        raise HTTPException(status_code=403, detail="Access denied for this MFI")
    return BatchSummaryResponse(**build_summary(db, batch))
