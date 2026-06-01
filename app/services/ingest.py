# File ingestion helpers for batch creation, file parsing, and MFI defaults.

from typing import List, Optional, Tuple

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MFIClient, UploadBatch
from app.utils import check_file_size, parse_csv, parse_json


def parse_file_content(content: bytes, filename: str) -> Tuple[List[str], List[dict]]:
    # Parse uploaded file bytes into headers and rows.
    if filename.lower().endswith(".csv"):
        try:
            return parse_csv(content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    if filename.lower().endswith(".json"):
        try:
            return parse_json(content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    raise HTTPException(status_code=400, detail="Unsupported file type. Only CSV and JSON are allowed.")


def create_batch(db: Session, mfi_id: str, filename: str, file_hash: str, file_content: bytes, uploader: str) -> UploadBatch:
    # Create an upload batch record for the incoming file.
    batch = UploadBatch(
        mfi_id=mfi_id,
        filename=filename,
        file_hash=file_hash,
        file_content=file_content,
        uploaded_by=uploader,
        status="pending",
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    return batch


def get_upload_batch_by_hash(db: Session, file_hash: str) -> Optional[UploadBatch]:
    statement = select(UploadBatch).where(UploadBatch.file_hash == file_hash)
    return db.execute(statement).scalars().first()


def get_batch(db: Session, batch_id: str) -> UploadBatch:
    batch = db.get(UploadBatch, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")
    return batch


def check_upload_size(content: bytes) -> None:
    # Validate upload size and translate errors into HTTP responses.
    try:
        check_file_size(content)
    except ValueError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc


def initialise_default_mfi(db: Session) -> None:
    statement = select(MFIClient).where(MFIClient.id == "mfi_1")
    default = db.execute(statement).scalars().first()
    if default is None:
        default = MFIClient(
            id="mfi_1",
            code="mfi_1",
            name="Default MFI",
            country="Rwanda",
            validation_profile={
                "status": ["Active", "Defaulted", "Closed", "Pending"],
                "loan_type": ["Personal", "Group", "Mortgage", "SME"],
            },
        )
        db.add(default)
        db.commit()
