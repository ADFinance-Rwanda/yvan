# Reporting helpers for batch, validation, and changelog queries.

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import LoanRecord, MFIClient, RecordChangelog, UploadBatch, ValidationError


def get_mfi(db: Session, mfi_id: str) -> MFIClient:
    # Fetch an MFI client or fail if not found.
    mfi = db.get(MFIClient, mfi_id)
    if mfi is None:
        raise ValueError("MFI not found")
    return mfi


def get_records_for_batch(db: Session, batch_id: str) -> List[LoanRecord]:
    statement = select(LoanRecord).where(LoanRecord.batch_id == batch_id)
    return db.execute(statement).scalars().all()


def get_validation_errors(db: Session, batch_id: str) -> List[ValidationError]:
    statement = select(ValidationError).where(ValidationError.batch_id == batch_id).order_by(ValidationError.row_number)
    return db.execute(statement).scalars().all()


def get_changelog(db: Session, loan_account: str) -> List[RecordChangelog]:
    statement = select(RecordChangelog).where(RecordChangelog.loan_account == loan_account).order_by(RecordChangelog.changed_at)
    return db.execute(statement).scalars().all()


def get_batches(db: Session, mfi_id: Optional[str] = None) -> List[UploadBatch]:
    statement = select(UploadBatch)
    if mfi_id:
        statement = statement.where(UploadBatch.mfi_id == mfi_id)
    statement = statement.order_by(UploadBatch.uploaded_at.desc())
    return db.execute(statement).scalars().all()


def get_risk_report(db: Session, mfi_id: Optional[str] = None, risk_level: Optional[str] = None) -> List[LoanRecord]:
    statement = select(LoanRecord).where(LoanRecord.risk_flag.in_(["High", "Medium"]))
    if mfi_id:
        statement = statement.where(LoanRecord.mfi_id == mfi_id)
    if risk_level:
        statement = statement.where(LoanRecord.risk_flag == risk_level)
    return db.execute(statement).scalars().all()
