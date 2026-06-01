# Routes for generating risk reports from processed loan records.

from typing import List, Optional

from fastapi import APIRouter, Depends

from app.auth import AuthInfo, get_current_auth
from app.database import get_db
from app.schemas import RiskReportEntryResponse
from app.services.report import get_risk_report

router = APIRouter()


@router.get("/risk-report", response_model=List[RiskReportEntryResponse])
def risk_report(
    risk_level: Optional[str] = None,
    mfi_id: Optional[str] = None,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> List[RiskReportEntryResponse]:
    if auth.role == "mfi_user":
        mfi_id = auth.mfi_id

    records = get_risk_report(db, mfi_id, risk_level)
    return [
        RiskReportEntryResponse(
            loan_account=record.loan_account,
            client_name=record.client_name,
            disbursed_amount=float(record.disbursed_amount),
            status=record.status,
            risk_flag=record.risk_flag,
        )
        for record in records
    ]
