# Routes for uploading and resuming batch file processing.

from typing import Dict, List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.auth import AuthInfo, get_current_auth, authorize_mfi
from app.config import ENCRYPTION_KEY
from app.database import get_db
from app.schemas import ErrorResponse, UploadResult
from app.utils import build_fernet, hash_bytes
from app.services.ingest import check_upload_size, create_batch, get_upload_batch_by_hash, parse_file_content, get_batch
from app.services.process import build_summary, process_batch

router = APIRouter()


@router.post("/upload", response_model=UploadResult, responses={409: {"model": ErrorResponse}})
async def upload_file(
    mfi_id: str = Form(...),
    file: UploadFile = File(...),
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> UploadResult:
    authorize_mfi(mfi_id, auth)
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    check_upload_size(content)
    file_hash = hash_bytes(content)
    existing = get_upload_batch_by_hash(db, file_hash)
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail={
                "error_code": "DUPLICATE_FILE",
                "message": "This file has already been uploaded.",
                "batch_id": existing.id,
            },
        )

    batch = create_batch(db, mfi_id, file.filename, file_hash, content, auth.name)
    processed = process_batch(db, batch, auth, build_fernet(ENCRYPTION_KEY))
    if processed.status == "pending_mapping":
        headers, _ = parse_file_content(content, file.filename)
        return UploadResult(
            batch_id=processed.id,
            status=processed.status,
            message="Field mapping is required before processing can continue.",
            needs_mapping=True,
            columns=headers,
        )

    summary = build_summary(db, processed)
    return UploadResult(batch_id=processed.id, status=processed.status, message="Batch processed", summary=summary)


@router.post("/upload/{batch_id}/resume", response_model=UploadResult)
async def resume_upload(
    batch_id: str,
    file: UploadFile = File(...),
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> UploadResult:
    batch = get_batch(db, batch_id)
    authorize_mfi(batch.mfi_id, auth)
    if batch.status != "interrupted":
        raise HTTPException(status_code=400, detail="Only interrupted batches can be resumed")

    content = await file.read()
    if hash_bytes(content) != batch.file_hash:
        raise HTTPException(status_code=400, detail="Uploaded file does not match the interrupted batch")

    batch.file_content = content
    db.add(batch)
    db.commit()

    processed = process_batch(db, batch, auth, build_fernet(ENCRYPTION_KEY), resume=True)
    summary = build_summary(db, processed)
    return UploadResult(batch_id=processed.id, status=processed.status, message="Batch resumed", summary=summary)
