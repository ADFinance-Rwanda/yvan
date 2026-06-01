# Process Flow

## Overview

This document describes how data moves through the system from the moment a user uploads a file to the point where results are available through the API.

---

## High-Level Flow

![Process flow](images/process_flow.svg)

---

## Sequence diagram

![Sequence diagram](images/sequence_diagram.svg)

---

## Detailed Step-by-Step Flow

### Step 1: File Upload

The user submits a file to `POST /upload`.

The system immediately checks:

1. Is the file format CSV or JSON? If not then reject
2. Is the file size within the allowed limit (10MB default)? If not then reject
3. Is the file non-empty and does it contain at least one data row? If not then reject
4. Has this exact file been uploaded before (content hash check)? If yes then reject with original batch ID

If all checks pass, the system assigns a unique `batch_id`, records the upload in the `upload_batches` table with status `pending`, and proceeds.

---

### Step 2: Field Mapping

The system reads the column headers from the uploaded file and checks whether a saved field mapping exists for the uploading MFI.

**If a saved mapping exists or column names exactly match system fields:**
The mapping is applied automatically and processing continues.

**If no mapping exists:**
The system returns the detected column headers to the caller. The user must submit a mapping via `POST /mappings` before processing can continue. The batch remains in `pending_mapping` status until a mapping is submitted.

Once a mapping is confirmed, the system validates that all required system fields are covered. If any required field is unmapped, the file is rejected with a list of the missing fields.

---

### Step 3: Number Format Normalisation

Before validation, the system normalises all numeric fields in every row:

- Strips currency symbols (RWF, RF, etc.)
- Removes thousands separators (commas, periods used as separators, spaces)
- Converts to a standard decimal number

If a value cannot be normalised after stripping known formatting, it is marked as a normalisation error and treated as an invalid value in the next step.

---

### Step 4: Record-Level Validation

The system iterates through every row and applies validation rules loaded from the MFI's validation profile:

| Check | Action on failure |
|---|---|
| Required fields present | Flag row, log missing field name |
| National ID is exactly 16 digits | Flag row, log format error |
| Disbursed amount is positive | Flag row, log value error |
| Repayment amount ≤ disbursed amount | Flag row, log constraint error |
| Due date is a valid ISO date | Flag row, log format error |
| Status is a valid enum value | Flag row, log allowed values |
| Loan type is one of: Personal, Group, Mortgage, SME | Flag row, log allowed values |
| Loan account is unique within the batch | Flag duplicate row |

Flagged rows are stored in the `validation_errors` table with their row number, field name, error code, and raw value. They are excluded from upsert processing but included in the rejected records export.

---

### Step 5: Smart Upsert

For each valid record, the system checks whether the `loan_account` already exists in the database:

**New record (loan_account not found):**
The record is inserted into `loan_records`. The batch insert count is incremented.

**Existing record, no change (all fields identical):**
The record is skipped. A `no_change` entry is logged. The batch skip count is incremented.

**Existing record, data changed (one or more fields differ):**
The existing record is updated. For each changed field, a change log entry is written to `record_changelog` recording the field name, previous value, new value, batch ID, and timestamp. The batch update count is incremented.

All upsert operations within a processing chunk are wrapped in a database transaction. If the transaction fails, no partial writes are committed and the batch is marked `interrupted` with the last successful row number recorded.

---

### Step 6: Risk Flag Assignment and Summary Calculation

For each inserted or updated record, the system assigns a risk flag:

| Condition | Risk Flag |
|---|---|
| status = `Defaulted` | High |
| status = `Pending` AND due_date < today | Medium |
| All other cases | Low |

The system then calculates and stores batch-level summary statistics:
- Total uploaded, inserted, updated, skipped, and invalid counts
- Total and average disbursed amount across inserted and updated records
- Counts grouped by status, branch, and loan type

The batch status is updated to `completed`.

---

### Step 7: Results Available via API

| Endpoint | Returns |
|---|---|
| `GET /summary/{batch_id}` | Aggregated statistics for this batch |
| `GET /records/{batch_id}` | All valid records for this batch |
| `GET /risk-report` | All high and medium risk records |
| `GET /validation-log/{batch_id}` | All flagged rows with error details |
| `GET /export/rejected/{batch_id}` | Downloadable CSV of rejected rows with error reasons |
| `GET /changelog/{loan_account}` | Full change history for a specific loan account |
| `GET /batches` | History of all upload batches |

---

### Step 8: Partial Upload Recovery

If a processing failure occurs mid-batch (server error, timeout, etc.):

1. The current transaction is rolled back, no partial chunk is committed
2. The batch status is set to `interrupted`
3. The last successfully committed row number is recorded on the batch
4. The user can call `POST /upload/{batch_id}/resume` to continue from the next unprocessed row
5. Already-processed rows are not reprocessed

---

## Error States

| Scenario | System Response |
|---|---|
| Unsupported file format | HTTP 400 — file rejected immediately |
| File too large | HTTP 413 — file rejected immediately |
| File empty or header-only | HTTP 400 — file rejected immediately |
| Duplicate file upload | HTTP 409 — returns original batch ID |
| Required fields not covered by mapping | HTTP 400 — lists unmapped fields |
| All records invalid | HTTP 200 — batch completed, summary shows 0 inserted/updated |
| Processing interrupted mid-batch | HTTP 500 — batch marked interrupted, resume endpoint available |
| Unauthorised access to another MFI's data | HTTP 403 |
| Server error during processing | HTTP 500 — generic error, full details in server log only |

---

## Summary

| Actor | Responsibilities |
|---|---|
| MFI Operations Manager | Upload file, submit field mapping, review results, download rejected records, fix errors, re-upload |
| ADFINANCE Account Manager | Oversee onboarding, access any MFI's data, review risk reports |
| ADFINANCE Support Engineer | Read-only access to all data, review change logs and validation history |
| System | Validate, normalise, upsert, calculate summaries, enforce RBAC, expose results |
| Database | Persist records, change log, errors, batch metadata, audit trail |