# Service helpers for inserting and updating loan records.

import datetime
from typing import List

from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import LoanRecord, RecordChangelog
from app.utils import decrypt_nid, encrypt_nid
from app.auth import AuthInfo


def assign_risk_flag(status: str, due_date: datetime.date) -> str:
    if status == "Defaulted":
        return "High"
    if status == "Pending" and due_date < datetime.date.today():
        return "Medium"
    return "Low"


def record_changed(existing: LoanRecord, normalized: dict, fernet: Fernet) -> bool:
    if decrypt_nid(fernet, existing.national_id) != normalized["national_id"]:
        return True

    fields = [
        "client_id",
        "client_name",
        "loan_type",
        "disbursed_amount",
        "repayment_amount",
        "due_date",
        "status",
        "branch",
        "loan_officer",
    ]
    for field_name in fields:
        if getattr(existing, field_name) != normalized[field_name]:
            return True
    return False


def upsert_record(db: Session, batch, normalized: dict, auth: AuthInfo, fernet: Fernet) -> str:
    statement = select(LoanRecord).where(
        LoanRecord.mfi_id == batch.mfi_id,
        LoanRecord.loan_account == normalized["loan_account"],
    )
    existing = db.execute(statement).scalars().first()
    risk_flag = assign_risk_flag(normalized["status"], normalized["due_date"])

    if existing is None:
        new_record = LoanRecord(
            mfi_id=batch.mfi_id,
            batch_id=batch.id,
            client_id=normalized["client_id"],
            client_name=normalized["client_name"],
            national_id=encrypt_nid(fernet, normalized["national_id"]),
            loan_account=normalized["loan_account"],
            loan_type=normalized["loan_type"],
            disbursed_amount=normalized["disbursed_amount"],
            repayment_amount=normalized["repayment_amount"],
            due_date=normalized["due_date"],
            status=normalized["status"],
            branch=normalized["branch"],
            loan_officer=normalized["loan_officer"],
            risk_flag=risk_flag,
        )
        db.add(new_record)
        return "inserted"

    if not record_changed(existing, normalized, fernet):
        return "skipped"

    changes: List[tuple[str, str, str]] = []
    for field_name in [
        "client_id",
        "client_name",
        "loan_type",
        "disbursed_amount",
        "repayment_amount",
        "due_date",
        "status",
        "branch",
        "loan_officer",
    ]:
        old_value = getattr(existing, field_name)
        new_value = normalized[field_name]
        if old_value != new_value:
            changes.append((field_name, str(old_value), str(new_value)))
            setattr(existing, field_name, new_value)

    if decrypt_nid(fernet, existing.national_id) != normalized["national_id"]:
        changes.append(("national_id", "****", "****"))
        existing.national_id = encrypt_nid(fernet, normalized["national_id"])

    existing.risk_flag = risk_flag
    existing.batch_id = batch.id
    db.add(existing)

    for field_name, previous_value, new_value in changes:
        changelog = RecordChangelog(
            loan_record_id=existing.id,
            loan_account=existing.loan_account,
            batch_id=batch.id,
            field_name=field_name,
            previous_value=previous_value,
            new_value=new_value,
            changed_by=auth.name,
        )
        db.add(changelog)

    return "updated"
