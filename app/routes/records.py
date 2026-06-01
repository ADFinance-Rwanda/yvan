# Routes for viewing processed loan records by batch.

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from app.auth import AuthInfo, get_current_auth, authorize_mfi, authorize_readonly
from app.config import ENCRYPTION_KEY
from app.database import get_db
from app.models import LoanRecord
from app.schemas import LoanRecordResponse, RecordsResponse
from app.services.ingest import get_batch
from app.services.report import get_records_for_batch
from app.utils import build_fernet, mask_nid

router = APIRouter()


def serialize_record(record: LoanRecord, fernet) -> LoanRecordResponse:
    return LoanRecordResponse(
        loan_account=record.loan_account,
        client_id=record.client_id,
        client_name=record.client_name,
        national_id=mask_nid(fernet.decrypt(record.national_id).decode("utf-8")),
        loan_type=record.loan_type,
        disbursed_amount=float(record.disbursed_amount),
        repayment_amount=float(record.repayment_amount),
        due_date=record.due_date,
        status=record.status,
        branch=record.branch,
        loan_officer=record.loan_officer,
        risk_flag=record.risk_flag,
    )


@router.get("/records", response_model=RecordsResponse)
def list_records(
    batch_id: Optional[str] = None,
    mfi_id: Optional[str] = None,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> RecordsResponse:
    authorize_readonly(auth)
    if auth.role == "mfi_user":
        mfi_id = auth.mfi_id

    if batch_id:
        batch = get_batch(db, batch_id)
        authorize_mfi(batch.mfi_id, auth)
        records = get_records_for_batch(db, batch_id)
    else:
        query = db.query(LoanRecord)
        if mfi_id:
            query = query.filter(LoanRecord.mfi_id == mfi_id)
        records = query.all()

    fernet = build_fernet(ENCRYPTION_KEY)
    return RecordsResponse(batch_id=batch_id or "", records=[serialize_record(record, fernet) for record in records])


@router.get("/records/{batch_id}", response_model=RecordsResponse)
def get_records(
    batch_id: str,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> RecordsResponse:
    authorize_readonly(auth)
    batch = get_batch(db, batch_id)
    authorize_mfi(batch.mfi_id, auth)
    records = get_records_for_batch(db, batch_id)
    fernet = build_fernet(ENCRYPTION_KEY)
    return RecordsResponse(batch_id=batch_id, records=[serialize_record(record, fernet) for record in records])
