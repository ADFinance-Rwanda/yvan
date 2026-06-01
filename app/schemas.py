# API schema definitions for request and response data structures.
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class ErrorResponse(BaseModel):
    error_code: str
    message: str
    details: Optional[Dict[str, Any]] = None


class UploadResult(BaseModel):
    batch_id: str
    status: str
    message: str
    needs_mapping: bool = False
    columns: Optional[List[str]] = None
    summary: Optional[Dict[str, Any]] = None


class MappingRequest(BaseModel):
    mfi_id: str
    mapping: Dict[str, str]
    batch_id: Optional[str] = None


class FieldMappingResponse(BaseModel):
    mfi_id: str
    mapping: Dict[str, str]


class LoanRecordResponse(BaseModel):
    loan_account: str
    client_id: str
    client_name: str
    national_id: str
    loan_type: str
    disbursed_amount: float
    repayment_amount: float
    due_date: date
    status: str
    branch: str
    loan_officer: str
    risk_flag: str


class ValidationEntryResponse(BaseModel):
    row_number: int
    field_name: str
    error_code: str
    error_message: str
    raw_value: Optional[str]


class ChangelogEntryResponse(BaseModel):
    loan_account: str
    field_name: str
    previous_value: Optional[str]
    new_value: Optional[str]
    batch_id: str
    changed_at: datetime
    changed_by: Optional[str]


class BatchSummaryResponse(BaseModel):
    batch_id: str
    mfi_id: str
    filename: str
    status: str
    total_records: int
    inserted_count: int
    updated_count: int
    skipped_count: int
    invalid_count: int
    total_disbursed: float
    avg_disbursed: float
    status_breakdown: Dict[str, int]
    branch_breakdown: Dict[str, int]
    loan_type_breakdown: Dict[str, int]


class BatchMetadataResponse(BaseModel):
    batch_id: str
    mfi_id: str
    filename: str
    uploaded_at: datetime
    uploaded_by: Optional[str]
    status: str
    total_records: int
    inserted_count: int
    updated_count: int
    skipped_count: int
    invalid_count: int


class RiskReportEntryResponse(BaseModel):
    loan_account: str
    client_name: str
    disbursed_amount: float
    status: str
    risk_flag: str


class RecordsResponse(BaseModel):
    batch_id: str
    records: List[LoanRecordResponse]


class ValidationLogResponse(BaseModel):
    batch_id: str
    errors: List[ValidationEntryResponse]


class ChangelogResponse(BaseModel):
    loan_account: str
    changes: List[ChangelogEntryResponse]


class BatchesResponse(BaseModel):
    batches: List[BatchMetadataResponse]
