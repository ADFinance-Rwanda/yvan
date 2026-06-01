# ADFINANCE Data Ingestion API

This repository contains the backend prototype for ADFINANCE data ingestion, validation, and reporting. It is built with FastAPI, SQLAlchemy, and SQLite.

## What this project does

- Accepts CSV or JSON loan upload files
- Validates required fields, numeric values, dates, and duplicate loan accounts
- Processes loan batches and creates/upserts loan records
- Encrypts national IDs in storage and masks them in responses
- Tracks validation errors, batch summaries, and record changelog history
- Exposes endpoints for summaries, records, validation logs, risk reports, mapping, and exports

## Setup and run locally

### 1. Clone the repository

```bash
git clone https://github.com/ADFinance-Rwanda/yvan.git
cd yvan
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example file and update values if needed:

```bash
cp .env.example .env
```

### 5. Start the API server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open the API documentation at:

- `http://127.0.0.1:8000/docs`

## Running tests

Execute the test suite:

```bash
pytest -q
```

Expected output:

```text
........
8 passed
```

Also verify Python syntax:

```bash
python3 -m py_compile app/**/*.py
```

## Docker support

Run the API with Docker Compose:

```bash
docker compose up --build
```

The application will be available at `http://localhost:8000`.

## API dashboard screenshot

The Swagger UI is available at `/docs` when the server is running.

![API Dashboard](/docs/images/API_Dashboard.png)

## Default API keys and current auth scope

This assessment does not implement a full user management system. Instead, the app uses environment-configured API keys to simulate users and roles. This is intentional so that I can focus on ingestion, validation, mapping, and reporting behavior.

The default keys are:

- `mfi_token` — simulates the MFI user role `mfi_user` for `mfi_1`
- `manager_token` — simulates an ADFINANCE account manager role `account_manager` with broader access
- `support_token` — simulates a support role `support_engineer` with read-only access

Use the header:

```http
Authorization: Bearer <token>
```

## Main API endpoints

- `POST /upload` — upload batch file and start processing
- `POST /upload/{batch_id}/resume` — resume interrupted upload
- `POST /mappings` — save field mappings and continue processing
- `GET /mappings/{mfi_id}` — fetch saved field mapping
- `GET /summary` — list batch summaries
- `GET /summary/{batch_id}` — fetch details for one batch
- `GET /records` — view processed loan records
- `GET /records/{batch_id}` — view records for a specific batch
- `GET /validation-log/{batch_id}` — fetch validation errors for a batch
- `GET /risk-report` — fetch flagged risk records
- `GET /changelog/{loan_account}` — fetch change history for a loan account
- `GET /export/rejected/{batch_id}` — download rejected rows CSV

## Example onboarding flow

### 1. Upload a file

```bash
curl -X POST http://127.0.0.1:8000/upload \
  -H "Authorization: Bearer mfi_token" \
  -F "mfi_id=mfi_1" \
  -F "file=@data/sample_data.csv"
```

If the upload requires field mapping, the response will include:

```json
{
  "batch_id": "<batch_id>",
  "status": "pending_mapping",
  "message": "Field mapping is required before processing can continue.",
  "needs_mapping": true,
  "columns": ["source_column_a", "source_column_b", "..."]
}
```

### 2. Send field mapping

```bash
curl -X POST http://127.0.0.1:8000/mappings \
  -H "Authorization: Bearer mfi_token" \
  -H "Content-Type: application/json" \
  -d '{
    "mfi_id": "mfi_1",
    "batch_id": "<batch_id>",
    "mapping": {
      "source_client_id": "client_id",
      "source_client_name": "client_name",
      "source_nid": "national_id",
      "source_loan_account": "loan_account",
      "source_loan_type": "loan_type",
      "source_disbursed": "disbursed_amount",
      "source_repayment": "repayment_amount",
      "source_due": "due_date",
      "source_status": "status",
      "source_branch": "branch",
      "source_officer": "loan_officer"
    }
  }'
```

### 3. View results

Fetch the batch summary:

```bash
curl -H "Authorization: Bearer mfi_token" http://127.0.0.1:8000/summary/<batch_id>
```

Fetch validation issues:

```bash
curl -H "Authorization: Bearer mfi_token" http://127.0.0.1:8000/validation-log/<batch_id>
```

Fetch processed loan records:

```bash
curl -H "Authorization: Bearer mfi_token" http://127.0.0.1:8000/records/<batch_id>
```

Fetch risk report:

```bash
curl -H "Authorization: Bearer mfi_token" http://127.0.0.1:8000/risk-report
```

## Sample API responses

### GET /

```json
{"status":"ok","message":"ADFINANCE ingestion API is running"}
```

### POST /upload

```json
{
  "batch_id": "3d0695ad-0dc3-4772-aba9-68e34a5163b6",
  "status": "completed",
  "message": "Batch processed",
  "needs_mapping": false,
  "columns": null,
  "summary": {
    "batch_id": "3d0695ad-0dc3-4772-aba9-68e34a5163b6",
    "mfi_id": "mfi_1",
    "filename": "sample_upload.csv",
    "status": "completed",
    "total_records": 1,
    "inserted_count": 1,
    "updated_count": 0,
    "skipped_count": 0,
    "invalid_count": 0,
    "total_disbursed": 100000.0,
    "avg_disbursed": 100000.0,
    "status_breakdown": {"Active": 1},
    "branch_breakdown": {"Branch X": 1},
    "loan_type_breakdown": {"Personal": 1}
  }
}
```

### GET /summary

```json
[
  {
    "batch_id": "3d0695ad-0dc3-4772-aba9-68e34a5163b6",
    "mfi_id": "mfi_1",
    "filename": "sample_upload.csv",
    "status": "completed",
    "total_records": 1,
    "inserted_count": 1,
    "updated_count": 0,
    "skipped_count": 0,
    "invalid_count": 0,
    "total_disbursed": 100000.0,
    "avg_disbursed": 100000.0,
    "status_breakdown": {"Active": 1},
    "branch_breakdown": {"Branch X": 1},
    "loan_type_breakdown": {"Personal": 1}
  }
]
```

### GET /summary/{batch_id}

```json
{
  "batch_id": "3d0695ad-0dc3-4772-aba9-68e34a5163b6",
  "mfi_id": "mfi_1",
  "filename": "sample_upload.csv",
  "status": "completed",
  "total_records": 1,
  "inserted_count": 1,
  "updated_count": 0,
  "skipped_count": 0,
  "invalid_count": 0,
  "total_disbursed": 100000.0,
  "avg_disbursed": 100000.0,
  "status_breakdown": {"Active": 1},
  "branch_breakdown": {"Branch X": 1},
  "loan_type_breakdown": {"Personal": 1}
}
```

### GET /records

```json
{
  "batch_id": "",
  "records": [
    {
      "loan_account": "LA100",
      "client_id": "C100",
      "client_name": "Eve Sample",
      "national_id": "************3456",
      "loan_type": "Personal",
      "disbursed_amount": 100000.0,
      "repayment_amount": 50000.0,
      "due_date": "2025-12-31",
      "status": "Active",
      "branch": "Branch X",
      "loan_officer": "Officer Z",
      "risk_flag": "Low"
    }
  ]
}
```

### GET /risk-report

```json
[]
```

### GET /validation-log/{batch_id}

```json
{
  "batch_id": "3d0695ad-0dc3-4772-aba9-68e34a5163b6",
  "errors": []
}
```

## Current test coverage and assessment alignment

The tests included in this repository focus on key functional flows:

- API availability and health check
- file upload success with exact headers
- invalid national ID validation and rejection
- duplicate file detection
- pending mapping workflow and batch processing
- validation log retrieval
- record retrieval with masked national ID values
- risk report generation for flagged records

A successful test run produces:

```bash
pytest -q
```

```text
........
8 passed
```

## Architecture and project structure

- `app/main.py` — FastAPI entry point and startup database seeding
- `app/database.py` — SQLAlchemy session and engine configuration
- `app/models.py` — ORM models for MFI clients, batches, loan records, validation errors, and changelog
- `app/services/` — business logic for ingestion, mapping, validation, processing, and reporting
- `app/routes/` — HTTP API endpoints
- `app/schemas.py` — request and response payload models
- `tests/` — automated tests
- `docs/` — business analysis, process flow, and architecture documentation


```

## Notes

- A default MFI client (`mfi_1`) is seeded on startup.
- National IDs are stored encrypted and masked in responses.
- Duplicate uploads are detected using file hashes.
- The API supports mapping uploads to system fields and reusing saved mappings per MFI.

In a complete implementation, the ideal onboarding and access flow would be:

1. An ADFINANCE Account Manager creates the MFI client record in the system.
2. The Account Manager issues a unique token or user credential for the MFI.
3. The MFI user uses that token to upload loan files, view summaries, and fetch reports.
4. Additional users (such as support engineers) receive their own role-based tokens.

For this prototype, those user and token management flows are not defined or implemented. The current default API keys are a stand-in to demonstrate role-based endpoint behavior.