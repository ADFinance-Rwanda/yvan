# Data Model

## Overview

The data model is built around six core entities: `MFIClient`, `FieldMapping`, `UploadBatch`, `LoanRecord`, `ValidationError`, and `RecordChangelog`. Together they capture the full lifecycle of a data upload from ingestion and field mapping through validation, upsert, and audit.

## Schema diagram

![Data schema](images/data_schema.png)

---

## Entity Relationship Summary

```
MFIClient → has many → FieldMapping
MFIClient → has many → UploadBatch

UploadBatch → has many → LoanRecord
UploadBatch → has many → ValidationError

LoanRecord → has one  → risk_flag (derived, stored as field)
LoanRecord → has many → RecordChangelog
```

---

## Entities

### MFIClient

Represents a microfinance institution that uses the system. Each MFI has its own isolated data scope.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | Primary key | Unique MFI identifier |
| `name` | VARCHAR(200) | Not null, unique | Institution name |
| `code` | VARCHAR(20) | Not null, unique | Short code used in references (e.g. `URWEGO-KGL-001`) |
| `country` | VARCHAR(50) | Not null, default `Rwanda` | Country of operation |
| `created_at` | TIMESTAMP | Not null, default now() | When the MFI was registered in the system |
| `is_active` | BOOLEAN | Not null, default true | Whether the MFI is currently active |

---

### FieldMapping

Stores the saved column mapping for an MFI. Allows repeat uploads without re-mapping.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | Primary key | Unique mapping identifier |
| `mfi_id` | UUID | Foreign key → MFIClient | The MFI this mapping belongs to |
| `mapping` | JSON | Not null | Key-value pairs: `{ "Full Name": "client_name", "NID": "national_id", ... }` |
| `created_at` | TIMESTAMP | Not null, default now() | When this mapping was saved |
| `updated_at` | TIMESTAMP | Not null | When this mapping was last updated |

---

### UploadBatch

Represents a single file upload event. Every uploaded file creates one batch record.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | Primary key | Unique batch identifier |
| `mfi_id` | UUID | Foreign key → MFIClient | The MFI this batch belongs to |
| `filename` | VARCHAR(255) | Not null | Original filename as uploaded |
| `file_hash` | VARCHAR(64) | Not null | SHA-256 hash of file content for duplicate detection |
| `uploaded_at` | TIMESTAMP | Not null, default now() | When the file was received |
| `uploaded_by` | VARCHAR(100) | Nullable | Uploader identity from the auth token |
| `status` | VARCHAR(20) | Not null | Batch status: `pending`, `pending_mapping`, `processing`, `completed`, `interrupted`, `failed` |
| `last_processed_row` | INTEGER | Nullable | Last successfully committed row. It is used for resume |
| `total_records` | INTEGER | Not null, default 0 | Total rows in the file |
| `inserted_count` | INTEGER | Not null, default 0 | Records newly inserted |
| `updated_count` | INTEGER | Not null, default 0 | Records updated due to changed data |
| `skipped_count` | INTEGER | Not null, default 0 | Records skipped due to no change |
| `invalid_count` | INTEGER | Not null, default 0 | Records that failed validation |
| `total_disbursed` | NUMERIC(15,2) | Not null, default 0 | Sum of disbursed amounts across inserted and updated records |
| `avg_disbursed` | NUMERIC(15,2) | Not null, default 0 | Average disbursed amount |

---

### LoanRecord

Represents a single valid loan record that passed validation and was inserted or updated via the upsert process.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | Primary key | Internal record identifier |
| `mfi_id` | UUID | Foreign key → MFIClient | The MFI this record belongs to |
| `batch_id` | UUID | Foreign key → UploadBatch | The batch that last inserted or updated this record |
| `client_id` | VARCHAR(50) | Not null | MFI's client identifier |
| `client_name` | VARCHAR(200) | Not null | Full name of the client |
| `national_id` | VARCHAR(255) | Not null | Rwanda 16-digit NID. Stored AES-256 encrypted |
| `loan_account` | VARCHAR(50) | Unique, not null | Unique loan account reference, natural key for upsert |
| `loan_type` | VARCHAR(20) | Not null | One of: `Personal`, `Group`, `Mortgage`, `SME` |
| `disbursed_amount` | NUMERIC(15,2) | Not null, > 0 | Amount disbursed in RWF |
| `repayment_amount` | NUMERIC(15,2) | Not null | Scheduled repayment amount in RWF |
| `due_date` | DATE | Not null | Repayment due date |
| `status` | VARCHAR(20) | Not null | One of: `Active`, `Defaulted`, `Closed`, `Pending` |
| `branch` | VARCHAR(100) | Not null | MFI branch name or code |
| `loan_officer` | VARCHAR(200) | Not null | Name or ID of the assigned loan officer |
| `risk_flag` | VARCHAR(10) | Not null | Derived at processing time: `High`, `Medium`, `Low` |
| `created_at` | TIMESTAMP | Not null, default now() | When this record was first inserted |
| `updated_at` | TIMESTAMP | Not null | When this record was last updated |

---

### ValidationError

Stores every row-level validation failure. One row in this table per error per row — a single row in the uploaded file can produce multiple entries.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | Primary key | Unique error identifier |
| `batch_id` | UUID | Foreign key → UploadBatch | The batch this error belongs to |
| `row_number` | INTEGER | Not null | Row number in the uploaded file (1-indexed, excluding header) |
| `field_name` | VARCHAR(100) | Not null | The field that failed validation |
| `error_code` | VARCHAR(50) | Not null | Machine-readable error code |
| `error_message` | VARCHAR(500) | Not null | Human-readable description of the failure |
| `raw_value` | TEXT | Nullable | The actual value that caused the failure (for debugging and export) |
| `created_at` | TIMESTAMP | Not null, default now() | When this error was recorded |

---

### RecordChangelog

Stores a field-level audit trail of every change made to a LoanRecord via the upsert process.

| Field | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | Primary key | Unique change entry identifier |
| `loan_account` | VARCHAR(50) | Not null, indexed | The loan account that was changed |
| `batch_id` | UUID | Foreign key → UploadBatch | The batch that triggered the change |
| `field_name` | VARCHAR(100) | Not null | The field that was changed |
| `previous_value` | TEXT | Nullable | The value before the update |
| `new_value` | TEXT | Nullable | The value after the update |
| `changed_at` | TIMESTAMP | Not null, default now() | When the change was applied |
| `changed_by` | VARCHAR(100) | Nullable | Identity of the uploader who triggered the change |

---

## Error Codes Reference

| Code | Description |
|---|---|
| `MISSING_REQUIRED_FIELD` | A required field is null or empty after mapping |
| `INVALID_NID_FORMAT` | National ID is not exactly 16 digits |
| `INVALID_AMOUNT` | Disbursed amount is zero or negative |
| `REPAYMENT_EXCEEDS_LOAN` | Repayment amount exceeds disbursed amount |
| `INVALID_DATE_FORMAT` | Due date is not a valid ISO 8601 date |
| `INVALID_STATUS` | Status value is not in the allowed list |
| `INVALID_LOAN_TYPE` | Loan type is not in the allowed list |
| `DUPLICATE_IN_BATCH` | Loan account appears more than once in this batch |
| `NUMBER_NORMALISATION_FAILED` | A numeric value could not be parsed after stripping known formatting |
| `UNMAPPED_REQUIRED_FIELD` | A required system field has no matching column in the mapping |

---

## Risk Flag Logic

Risk flags are derived at processing time and stored on `LoanRecord`.

| Condition | Risk Flag |
|---|---|
| `status = 'Defaulted'` | High |
| `status = 'Pending'` AND `due_date < today` | Medium |
| All other cases | Low |

---

## Encryption

The `national_id` field on `LoanRecord` is encrypted at rest using AES-256. Encryption and decryption are handled transparently by the application layer using a key loaded from the `ENCRYPTION_KEY` environment variable. The raw value is never written to the database unencrypted. API responses always return the masked form (last 4 digits only).

---

## Indexes

| Table | Column(s) | Reason |
|---|---|---|
| `loan_records` | `mfi_id` | Scope all queries to the correct MFI |
| `loan_records` | `batch_id` | Filter records by batch |
| `loan_records` | `loan_account` | Upsert lookup and changelog queries |
| `loan_records` | `status` | Filter by status in risk report |
| `loan_records` | `risk_flag` | Filter by risk level |
| `loan_records` | `branch` | Group by branch in summary |
| `validation_errors` | `batch_id` | Retrieve all errors for a batch |
| `record_changelog` | `loan_account` | Retrieve full change history for a record |
| `record_changelog` | `batch_id` | Retrieve all changes for a batch |
| `upload_batches` | `mfi_id` | Filter batch history by MFI |
| `upload_batches` | `file_hash` | Duplicate upload detection |
| `upload_batches` | `uploaded_at` | Sort batch history by date |
| `field_mappings` | `mfi_id` | Retrieve saved mapping for an MFI |

---

## Notes

- `national_id` is stored encrypted. The encryption key must be rotated as part of a key management policy before production deployment.
- Monetary values use `NUMERIC(15,2)` to avoid floating-point precision issues.
- All primary keys use UUID to support future distributed or multi-instance deployments.
- The `uploaded_by` and `changed_by` fields are populated from the auth token in requests. In this prototype they are set from a static API key identifier.
- Currency is assumed to be RWF throughout. A `currency` column should be added when multi-currency support is introduced.
- Data retention rules (archiving or deletion of old batches and records) are to be confirmed against BNR requirements before production deployment. No automatic deletion is implemented in this version.