# Service helpers for validating uploaded loan records.

import datetime
from typing import Dict, List, Set, Tuple

from app.config import REQUIRED_SYSTEM_FIELDS
from app.models import ValidationError
from app.services.normalise import normalize_number, parse_date_value


def validate_record(
    row_number: int,
    mapped_row: dict,
    mfi_profile: dict,
    duplicate_accounts: Set[str],
) -> Tuple[dict, List[ValidationError]]:
    errors: List[ValidationError] = []
    normalized = {}

    loan_account = str(mapped_row.get("loan_account", "")).strip()
    if not loan_account:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="loan_account",
                error_code="MISSING_REQUIRED_FIELD",
                error_message="loan_account is required.",
                raw_value=str(mapped_row.get("loan_account")),
            )
        )
    elif loan_account in duplicate_accounts:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="loan_account",
                error_code="DUPLICATE_IN_BATCH",
                error_message="Duplicate loan_account found in the same batch.",
                raw_value=loan_account,
            )
        )
    normalized["loan_account"] = loan_account

    client_id = str(mapped_row.get("client_id", "")).strip()
    if not client_id:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="client_id",
                error_code="MISSING_REQUIRED_FIELD",
                error_message="client_id is required.",
                raw_value=str(mapped_row.get("client_id")),
            )
        )
    normalized["client_id"] = client_id

    client_name = str(mapped_row.get("client_name", "")).strip()
    if not client_name:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="client_name",
                error_code="MISSING_REQUIRED_FIELD",
                error_message="client_name is required.",
                raw_value=str(mapped_row.get("client_name")),
            )
        )
    normalized["client_name"] = client_name

    national_id = str(mapped_row.get("national_id", "")).strip()
    if not national_id:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="national_id",
                error_code="MISSING_REQUIRED_FIELD",
                error_message="national_id is required.",
                raw_value=national_id,
            )
        )
    elif not national_id.isdigit() or len(national_id) != 16:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="national_id",
                error_code="INVALID_NID_FORMAT",
                error_message="National ID must be exactly 16 digits.",
                raw_value=national_id,
            )
        )
    normalized["national_id"] = national_id

    try:
        disbursed_amount = normalize_number(mapped_row.get("disbursed_amount"))
    except ValueError:
        disbursed_amount = None
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="disbursed_amount",
                error_code="NUMBER_NORMALISATION_FAILED",
                error_message="disbursed_amount could not be normalised.",
                raw_value=str(mapped_row.get("disbursed_amount")),
            )
        )

    if disbursed_amount is None:
        if str(mapped_row.get("disbursed_amount", "")).strip() == "":
            errors.append(
                ValidationError(
                    batch_id="",
                    row_number=row_number,
                    field_name="disbursed_amount",
                    error_code="MISSING_REQUIRED_FIELD",
                    error_message="disbursed_amount is required.",
                    raw_value=str(mapped_row.get("disbursed_amount")),
                )
            )
    elif disbursed_amount <= 0:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="disbursed_amount",
                error_code="INVALID_AMOUNT",
                error_message="disbursed_amount must be greater than zero.",
                raw_value=str(mapped_row.get("disbursed_amount")),
            )
        )
    normalized["disbursed_amount"] = disbursed_amount

    try:
        repayment_amount = normalize_number(mapped_row.get("repayment_amount"))
    except ValueError:
        repayment_amount = None
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="repayment_amount",
                error_code="NUMBER_NORMALISATION_FAILED",
                error_message="repayment_amount could not be normalised.",
                raw_value=str(mapped_row.get("repayment_amount")),
            )
        )
    normalized["repayment_amount"] = repayment_amount

    if repayment_amount is not None and disbursed_amount is not None and repayment_amount > disbursed_amount:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="repayment_amount",
                error_code="REPAYMENT_EXCEEDS_LOAN",
                error_message="repayment_amount must not exceed disbursed_amount.",
                raw_value=str(mapped_row.get("repayment_amount")),
            )
        )

    try:
        due_date = parse_date_value(mapped_row.get("due_date"))
    except ValueError:
        due_date = None
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="due_date",
                error_code="INVALID_DATE_FORMAT",
                error_message="due_date must be a valid ISO 8601 date.",
                raw_value=str(mapped_row.get("due_date")),
            )
        )

    if due_date is None:
        if str(mapped_row.get("due_date", "")).strip() == "":
            errors.append(
                ValidationError(
                    batch_id="",
                    row_number=row_number,
                    field_name="due_date",
                    error_code="MISSING_REQUIRED_FIELD",
                    error_message="due_date is required.",
                    raw_value=str(mapped_row.get("due_date")),
                )
            )
    normalized["due_date"] = due_date

    status = str(mapped_row.get("status", "")).strip()
    if not status:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="status",
                error_code="MISSING_REQUIRED_FIELD",
                error_message="status is required.",
                raw_value=status,
            )
        )
    elif status not in mfi_profile["status"]:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="status",
                error_code="INVALID_STATUS",
                error_message=f"status must be one of: {', '.join(mfi_profile['status'])}",
                raw_value=status,
            )
        )
    normalized["status"] = status

    loan_type = str(mapped_row.get("loan_type", "")).strip()
    if not loan_type:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="loan_type",
                error_code="MISSING_REQUIRED_FIELD",
                error_message="loan_type is required.",
                raw_value=loan_type,
            )
        )
    elif loan_type not in mfi_profile["loan_type"]:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="loan_type",
                error_code="INVALID_LOAN_TYPE",
                error_message=f"loan_type must be one of: {', '.join(mfi_profile['loan_type'])}",
                raw_value=loan_type,
            )
        )
    normalized["loan_type"] = loan_type

    branch = str(mapped_row.get("branch", "")).strip()
    if not branch:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="branch",
                error_code="MISSING_REQUIRED_FIELD",
                error_message="branch is required.",
                raw_value=branch,
            )
        )
    normalized["branch"] = branch

    loan_officer = str(mapped_row.get("loan_officer", "")).strip()
    if not loan_officer:
        errors.append(
            ValidationError(
                batch_id="",
                row_number=row_number,
                field_name="loan_officer",
                error_code="MISSING_REQUIRED_FIELD",
                error_message="loan_officer is required.",
                raw_value=loan_officer,
            )
        )
    normalized["loan_officer"] = loan_officer

    return normalized, errors
