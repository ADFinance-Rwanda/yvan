# Processing and summary helpers for uploaded batches.

from decimal import Decimal
from typing import Dict, List, Optional, Set, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import AuthInfo
from app.models import LoanRecord, UploadBatch, ValidationError
from app.services.ingest import parse_file_content
from app.services.mapping import apply_field_mapping, build_identity_mapping, mapping_is_complete, get_saved_mapping
from app.services.report import get_mfi
from app.services.upsert import upsert_record
from app.services.validate import validate_record
from app.utils import headers_match_system_fields

CHUNK_SIZE = 500


def compute_breakdowns(db: Session, batch: UploadBatch) -> Tuple[Dict[str, int], Dict[str, int], Dict[str, int]]:
    # Build summary breakdowns for status, branch, and loan type.
    status_counts = {
        status: count
        for status, count in db.query(LoanRecord.status, func.count(LoanRecord.id))
        .filter(LoanRecord.batch_id == batch.id)
        .group_by(LoanRecord.status)
    }
    branch_counts = {
        branch: count
        for branch, count in db.query(LoanRecord.branch, func.count(LoanRecord.id))
        .filter(LoanRecord.batch_id == batch.id)
        .group_by(LoanRecord.branch)
    }
    loan_type_counts = {
        loan_type: count
        for loan_type, count in db.query(LoanRecord.loan_type, func.count(LoanRecord.id))
        .filter(LoanRecord.batch_id == batch.id)
        .group_by(LoanRecord.loan_type)
    }
    return status_counts, branch_counts, loan_type_counts


def build_summary(db: Session, batch: UploadBatch) -> dict:
    status_breakdown, branch_breakdown, loan_type_breakdown = compute_breakdowns(db, batch)
    return {
        "batch_id": batch.id,
        "mfi_id": batch.mfi_id,
        "filename": batch.filename,
        "status": batch.status,
        "total_records": batch.total_records,
        "inserted_count": batch.inserted_count,
        "updated_count": batch.updated_count,
        "skipped_count": batch.skipped_count,
        "invalid_count": batch.invalid_count,
        "total_disbursed": float(batch.total_disbursed or 0),
        "avg_disbursed": float(batch.avg_disbursed or 0),
        "status_breakdown": status_breakdown,
        "branch_breakdown": branch_breakdown,
        "loan_type_breakdown": loan_type_breakdown,
    }


def process_chunk(
    db: Session,
    batch: UploadBatch,
    chunk: List[Tuple[int, dict]],
    mfi_profile: dict,
    duplicate_accounts: Set[str],
    auth: AuthInfo,
    fernet,
) -> None:
    # Process a batch of rows, validate them, and upsert records.
    for row_number, mapped in chunk:
        normalized, validation_errors = validate_record(
            row_number,
            mapped,
            mfi_profile,
            duplicate_accounts,
        )

        if validation_errors:
            for error in validation_errors:
                error.batch_id = batch.id
                db.add(error)
            batch.invalid_count += 1
            batch.last_processed_row = row_number
            db.add(batch)
            continue

        result = upsert_record(db, batch, normalized, auth, fernet)
        if result == "inserted":
            batch.inserted_count += 1
            batch.total_disbursed += normalized["disbursed_amount"]
        elif result == "updated":
            batch.updated_count += 1
            batch.total_disbursed += normalized["disbursed_amount"]
        else:
            batch.skipped_count += 1

        batch.last_processed_row = row_number
        db.add(batch)


def process_batch(db: Session, batch: UploadBatch, auth: AuthInfo, fernet, resume: bool = False) -> UploadBatch:
    # Process an uploaded batch end-to-end, including mapping and validation.
    headers, raw_rows = parse_file_content(batch.file_content, batch.filename)
    if not raw_rows:
        batch.status = "failed"
        db.add(batch)
        db.commit()
        raise ValueError("Uploaded file contains no data rows")

    saved_mapping = get_saved_mapping(db, batch.mfi_id)
    if headers_match_system_fields(headers):
        mapping = build_identity_mapping(headers)
    elif saved_mapping is not None and mapping_is_complete(saved_mapping.mapping):
        mapping = saved_mapping.mapping
    else:
        batch.status = "pending_mapping"
        db.add(batch)
        db.commit()
        return batch

    mapped_rows = [(index, apply_field_mapping(row, mapping)) for index, row in enumerate(raw_rows, start=1)]
    loan_accounts = [str(mapped["loan_account"]).strip() for _, mapped in mapped_rows if mapped.get("loan_account")]
    duplicate_accounts = {account for account in loan_accounts if loan_accounts.count(account) > 1}

    if not resume:
        batch.inserted_count = 0
        batch.updated_count = 0
        batch.skipped_count = 0
        batch.invalid_count = 0
        batch.total_disbursed = Decimal(0)
        batch.avg_disbursed = Decimal(0)

    batch.total_records = len(raw_rows)
    batch.status = "processing"
    db.add(batch)
    db.commit()

    mfi = get_mfi(db, batch.mfi_id)
    chunk: List[Tuple[int, dict]] = []
    for row_number, mapped in mapped_rows:
        if resume and batch.last_processed_row and row_number <= batch.last_processed_row:
            continue
        chunk.append((row_number, mapped))
        if len(chunk) >= CHUNK_SIZE:
            process_chunk(db, batch, chunk, mfi.validation_profile, duplicate_accounts, auth, fernet)
            db.commit()
            chunk = []

    if chunk:
        process_chunk(db, batch, chunk, mfi.validation_profile, duplicate_accounts, auth, fernet)
        db.commit()

    if batch.inserted_count + batch.updated_count > 0:
        batch.avg_disbursed = batch.total_disbursed / Decimal(batch.inserted_count + batch.updated_count)
    else:
        batch.avg_disbursed = Decimal(0)

    batch.status = "completed"
    db.add(batch)
    db.commit()
    return batch
