# Architecture

## Overview

The application follows a simple, layered backend architecture using Python and FastAPI. The design prioritises clarity, maintainability, and ease of review over unnecessary complexity. It is intentionally scoped as an internal API-only prototype, with clear extension points for production hardening.

No frontend is built for this prototype. All interaction is via the REST API, documented automatically by FastAPI at `/docs`.

---

## Technology Stack

| Layer | Technology | Reason |
|---|---|---|
| API framework | FastAPI (Python) | Fast to build, automatic OpenAPI docs, async support, strong validation via Pydantic |
| Database | SQLite (dev) / PostgreSQL (production) | SQLite requires zero setup for local review; PostgreSQL is the production-grade choice |
| ORM | SQLAlchemy | Standard Python ORM, works with both SQLite and PostgreSQL |
| Data validation | Pydantic + custom validators | Clean, declarative validation rules in one place |
| Encryption | Python `cryptography` library (AES-256) | Encrypt NID values at rest |
| File parsing | Python `csv` module + `json` module | No heavy dependencies for basic file parsing |
| Auth (prototype) | Static API keys via environment variables | Simple to configure for review; designed for replacement with OAuth2/JWT |
| Containerisation | Docker + Docker Compose | Single-command setup, consistent environment |
| Testing | pytest | Standard Python testing framework |

---
## Architecture Diagram

![Architecture diagram](images/Architecture.svg)

---
## Application Structure

```
app/
├── main.py                  # FastAPI app initialisation and router registration
├── database.py              # SQLAlchemy engine and session setup
├── models.py                # ORM models: MFIClient, FieldMapping, UploadBatch,
│                            #   LoanRecord, ValidationError, RecordChangelog
├── schemas.py               # Pydantic schemas for request/response validation
├── config.py                # Environment variable loading (DB URL, encryption key, API keys)
├── auth.py                  # RBAC enforcement: role resolution from API key, access checks
├── services/
│   ├── ingest.py            # File parsing, hash check, batch creation
│   ├── mapping.py           # Field mapping logic: auto-detect, apply, save
│   ├── normalise.py         # Number format normalisation before validation
│   ├── validate.py          # Record-level validation rules, per-MFI profile loading
│   ├── upsert.py            # Smart upsert: insert / update / skip logic and changelog
│   ├── process.py           # Risk flag assignment and summary calculation
│   ├── export.py            # Rejected records CSV generation
│   └── report.py            # Risk report, validation log, changelog queries
└── routes/
    ├── upload.py            # POST /upload, POST /upload/{batch_id}/resume
    ├── mappings.py          # POST /mappings, GET /mappings/{mfi_id}
    ├── records.py           # GET /records, GET /records/{batch_id}
    ├── summary.py           # GET /summary, GET /summary/{batch_id}
    ├── risk.py              # GET /risk-report
    ├── validation.py        # GET /validation-log/{batch_id}
    ├── changelog.py         # GET /changelog/{loan_account}
    ├── export.py            # GET /export/rejected/{batch_id}
    └── batches.py           # GET /batches
```

---

## Request Lifecycle

```
HTTP Request + Authorization header
    ↓
auth.py — resolve role from API key, enforce endpoint access rules
    ↓
FastAPI Router (routes/)
    ↓
Service Layer (services/)
  ├── ingest.py      → Parse file, hash check, create batch
  ├── mapping.py     → Apply or request field mapping
  ├── normalise.py   → Normalise number formats
  ├── validate.py    → Apply validation rules per MFI profile
  ├── upsert.py      → Insert / update / skip, write changelog
  ├── process.py     → Assign risk flags, calculate summaries
  ├── export.py      → Generate rejected records CSV
  └── report.py      → Query and format output
    ↓
Database Layer (SQLAlchemy + encryption layer for NID)
    ↓
HTTP Response (Pydantic schema → JSON)
```

---

## Key Design Decisions

### Validation rules are centralised and MFI-aware

All validation logic lives in `services/validate.py`. Rules are loaded from the MFI's validation profile before processing begins. This means adding a new rule or adjusting allowed values for a specific MFI requires no changes to application logic, only a configuration update.

### Field mapping decouples the system from MFI spreadsheet formats

Rather than requiring MFIs to reformat their files, the system uses a saved field mapping to translate their column names to system fields. The mapping is stored per MFI and applied automatically on subsequent uploads, reducing friction for repeat users.

### Number normalisation runs before validation, not as part of it

Normalisation is a separate step handled by `services/normalise.py`. This keeps validation rules clean and focused on business logic rather than formatting concerns. It also makes it easy to test normalisation independently.

### Smart upsert replaces hard duplicate rejection

Instead of rejecting any record whose `loan_account` already exists, the system compares field values and takes the appropriate action (insert, update, or skip). This reflects how real MFI data works — files are frequently corrected and re-submitted. The change log provides a full audit trail of every update.

### Partial upload recovery uses chunked transactional writes

Processing is done in configurable chunks (default: 500 rows). Each chunk is wrapped in a database transaction. If a failure occurs, only the current chunk is rolled back. The `last_processed_row` on the batch allows processing to resume cleanly from the next chunk.

### RBAC is enforced at the API layer, not the database layer

Role resolution happens in `auth.py` on every request. MFI scoping is enforced by injecting the `mfi_id` from the resolved token into all service layer queries. This means an `mfi_user` token can never receive data for another institution regardless of what parameters they pass.

### Encryption is transparent to the rest of the application

NID encryption and decryption are handled in the database model layer. The rest of the application works with plaintext NID values in memory. Only the value written to and read from the database is encrypted. API responses always return the masked form.

### SQLite for development, PostgreSQL for production

The database connection string is read from the `DATABASE_URL` environment variable. No code changes are needed to switch between environments.

---

## API Design

The API follows RESTful conventions. All responses are JSON. All endpoints require an `Authorization: Bearer <api_key>` header.

Error responses follow a consistent structure:

```json
{
  "error_code": "INVALID_NID_FORMAT",
  "message": "The national ID in row 14 must be exactly 16 digits.",
  "details": {
    "row": 14,
    "field": "national_id",
    "raw_value": "11998781234"
  }
}
```

FastAPI generates interactive API documentation automatically at `/docs` (Swagger UI) and `/redoc`.

---

## Infrastructure

```
┌───────────────────────────────────────────────┐
│                Docker Compose                 │
│                                               │
│  ┌─────────────────┐    ┌──────────────────┐  │
│  │   FastAPI App   │    │   PostgreSQL     │  │
│  │   (port 8000)   │◄──►│   (port 5432)    │  │
│  └─────────────────┘    └──────────────────┘  │
└───────────────────────────────────────────────┘
```

Environment variables required:

| Variable | Description |
|---|---|
| `DATABASE_URL` | SQLAlchemy connection string |
| `ENCRYPTION_KEY` | AES-256 key for NID encryption (base64 encoded) |
| `API_KEYS` | Comma-separated list of `key:role:mfi_id` entries for prototype auth |

---

## What Won't Be Implemented for This Prototype

| Feature | Note |
|---|---|
| Frontend / dashboard | No frontend is built. All interaction is via the REST API. |
| Full identity provider (OAuth2 / SSO) | Prototype uses static API keys. A proper auth system is a high-priority future enhancement. |
| Per-MFI status and branch code configuration | Global defaults are used. Per-MFI overrides are a critical future enhancement. |
| Direct ADBANKING / Quantum integration | Validated data can be pushed to ADBANKING via their API as a future enhancement. |
| Async background processing | Large files benefit from task queue processing (Celery + Redis). Synchronous processing is appropriate for the prototype scale. |
| Data retention policy engine | BNR retention rules to be confirmed. No automatic deletion in this version. |
| Rate limiting | Should be added at the API gateway or reverse proxy layer in production. |

---

## Trade-offs

- **Static API keys vs proper auth**: The prototype uses static keys for simplicity. Before production, these must be replaced with an OAuth2/JWT system integrated with ADFINANCE's identity provider.
- **Synchronous vs async processing**: Chunked synchronous processing handles files up to ~10,000 records comfortably. Beyond that, a task queue (Celery, RQ) would allow the upload endpoint to return immediately while processing continues in the background.
- **SQLite vs PostgreSQL**: SQLite has no support for AES-256 column-level encryption natively — the encryption is handled in the application layer, which works for both databases. PostgreSQL's `pgcrypto` extension could be used as an alternative in production.
- **File storage**: Uploaded files are processed in memory and not persisted to disk. A production system should store original files in object storage (e.g. S3-compatible) for audit and resume purposes.
- **Multi-tenancy isolation**: MFI data isolation is enforced at the query level via `mfi_id`. Row-level security (RLS) in PostgreSQL could provide an additional database-level enforcement layer in production.