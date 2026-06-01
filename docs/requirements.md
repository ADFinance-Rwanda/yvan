# Requirements

## Functional Requirements

### FR-01: Data Ingestion

- The system must allow users to upload a file containing loan or client data
- Supported file formats must include CSV and JSON
- The system must reject files in unsupported formats with a clear error message
- The system must reject files that exceed a configurable size limit (default: 10MB)
- The system must reject empty files or files containing only a header row
- The system must detect and reject duplicate file uploads based on file content hash
- Each accepted upload must be assigned a unique batch ID and timestamp
- The system must support partial upload recovery: if processing fails mid-file, the batch must be marked as `interrupted` and the last successfully processed row must be recorded so processing can be resumed without restarting from row one

### FR-02: Field Mapping

Because each MFI may use different column names in their spreadsheets, the system must allow users to map their file's column headers to the system's expected fields before validation begins.

- After a file is uploaded, the system must return the list of column headers detected in the file
- The user must be able to submit a mapping that links each detected column to the corresponding system field
- The system must validate that all required system fields are covered by the mapping before proceeding
- If the user's file already uses the exact system field names, mapping must be skipped automatically
- Field mappings must be saveable per MFI so that repeat uploads from the same institution do not require re-mapping

Required system fields that must be mapped:

| System Field | Description |
|---|---|
| `client_id` | MFI client identifier |
| `client_name` | Full name of the client |
| `national_id` | Rwanda 16-digit national ID |
| `loan_account` | Unique loan account reference |
| `loan_type` | Type of loan |
| `disbursed_amount` | Amount disbursed in RWF |
| `repayment_amount` | Scheduled repayment amount |
| `due_date` | Repayment due date |
| `status` | Current loan status |
| `branch` | MFI branch name or code |
| `loan_officer` | Assigned loan officer |

### FR-03: Number Format Normalisation

MFIs may format numbers differently depending on their locale or spreadsheet software. The system must normalise numeric values before validation, not reject them outright.

- Values formatted with comma as thousands separator (e.g. `500,000`) must be converted to `500000`
- Values formatted with period as thousands separator (e.g. `500.000`) must be converted to `500000`
- Values with currency symbols (e.g. `RWF 500,000` or `500 000 RWF`) must have the symbol stripped before parsing
- Values with spaces as thousands separators (e.g. `500 000`) must be normalised
- If a value cannot be normalised into a valid number after stripping known formatting, it must be flagged as a validation error

### FR-04: File-Level Validation

- The system must verify that the uploaded file is UTF-8 encoded
- The system must verify that all required system fields are covered by the active field mapping before processing records
- If any required field is unmapped, the file must be rejected with a specific error listing the unmapped fields

### FR-05: Record-Level Validation

The system must validate each record after field mapping and number normalisation have been applied, and flag any row that fails the following checks:

| Rule | Check |
|---|---|
| Required fields | `client_id`, `loan_account`, `disbursed_amount`, `due_date`, `status` must not be null or empty |
| National ID format | Must be exactly 16 digits (Rwanda NID standard) |
| Loan amount | `disbursed_amount` must be a positive number greater than zero |
| Repayment amount | `repayment_amount` must not exceed `disbursed_amount` |
| Due date | Must be a valid date in ISO 8601 format (YYYY-MM-DD) |
| Status | Must be one of: `Active`, `Defaulted`, `Closed`, `Pending` |
| Loan type | Must be one of: `Personal`, `Group`, `Mortgage`, `SME` |
| Duplicate records | No two records in the same batch may share the same `loan_account` value |

### FR-06: Smart Upsert (Insert and Update Logic)

Rather than rejecting records that already exist in the database, the system must apply intelligent upsert logic:

- If a record's `loan_account` does not exist in the database, then insert the record
- If a record's `loan_account` exists and all field values are 100% identical then skip the record and log it as `no_change`
- If a record's `loan_account` exists but one or more field values have changed then update the record and log a change entry showing the previous value, the new value, the field name, and the timestamp of the change

The change log must be persisted and queryable per batch and per loan account.

### FR-07: Validation Rules Per MFI

- Each MFI client must have a configurable validation profile stored in the system
- The validation profile must define the allowed values for `loan_type` and `status` for that institution
- For this version, the global default loan types are: `Personal`, `Group`, `Mortgage`, `SME`
- Per-MFI overrides for `status` enum values and branch code validation are noted as critical future enhancements, see Future Enhancements section (It will not be covered in this assessment)
- The validation engine must load the correct profile for the MFI associated with the upload before applying record-level rules

### FR-08: Role-Based Access Control (RBAC)

No frontend is built for this prototype. RBAC is implemented at the API level only.

- The system must support three roles: `mfi_user`, `account_manager`, and `support_engineer`
- API endpoints must enforce the following access rules:

| Endpoint | mfi_user | account_manager | support_engineer |
|---|---|---|---|
| `POST /upload` | Own MFI only | Any MFI | No |
| `GET /records/{batch_id}` | Own MFI only | Any MFI | Any MFI (read-only) |
| `GET /summary/{batch_id}` | Own MFI only | Any MFI | Any MFI (read-only) |
| `GET /risk-report` | Own MFI only | Any MFI | Any MFI (read-only) |
| `GET /validation-log/{batch_id}` | Own MFI only | Any MFI | Any MFI (read-only) |
| `GET /batches` | Own MFI only | Any MFI | Any MFI (read-only) |
| `GET /export/rejected/{batch_id}` | Own MFI only | Any MFI | No |
| `POST /mappings` | Own MFI only | Any MFI | No |
| `GET /admin/mfi` | No | Yes | No |

- Role assignment is managed via API key or JWT token in the `Authorization` header (in the future implementations)
- In this prototype, tokens are statically configured via environment variables. A full identity provider integration is a future enhancement.

### FR-09: Rejected Records Export

- The system must provide an endpoint to export all rejected records from a given batch as a downloadable CSV file
- The exported file must include all original columns from the uploaded file plus an additional `error_reason` column listing all validation errors for that row
- The export must preserve the original row numbers so the user can locate rows in their source spreadsheet
- The export filename must follow the pattern: `rejected_{batch_id}_{timestamp}.csv`

### FR-10: Data Processing

- The system must calculate and store the following summary statistics per upload batch:
  - Total number of records uploaded
  - Total number of inserted records
  - Total number of updated records
  - Total number of skipped records (no change)
  - Total number of invalid (flagged) records
  - Total disbursed amount across inserted and updated records
  - Average disbursed amount across inserted and updated records
  - Count of records grouped by status
  - Count of records grouped by branch
  - Count of records grouped by loan type
- The system must assign a risk flag to each valid record:
  - **High risk**: status is `Defaulted`
  - **Medium risk**: status is `Pending` and due date is in the past
  - **Low risk**: all other cases

### FR-11: API Endpoints

The system must expose the following HTTP endpoints:

| Method | Endpoint | Description |
|---|---|---|
| POST | `/upload` | Upload a CSV or JSON file for processing |
| POST | `/upload/{batch_id}/resume` | Resume a previously interrupted batch |
| POST | `/mappings` | Save a field mapping for an MFI |
| GET | `/mappings/{mfi_id}` | Retrieve the saved field mapping for an MFI |
| GET | `/records` | Return all processed records with optional filters |
| GET | `/records/{batch_id}` | Return records for a specific upload batch |
| GET | `/summary` | Return aggregated summary statistics |
| GET | `/summary/{batch_id}` | Return summary for a specific batch |
| GET | `/risk-report` | Return all records flagged as high or medium risk |
| GET | `/validation-log/{batch_id}` | Return all validation errors for a specific batch |
| GET | `/changelog/{loan_account}` | Return the full change history for a loan account |
| GET | `/batches` | Return a list of all upload batches with metadata |
| GET | `/export/rejected/{batch_id}` | Download rejected records as CSV |

### FR-12: Error Handling

- The system must return structured error responses in JSON format for all failure cases
- Error responses must include: an error code, a human-readable message, and where applicable a list of affected fields or row numbers
- The system must never return a raw stack trace or unhandled exception to the client

### FR-13: Audit Logging

- The system must log every upload event including: batch ID, upload timestamp, filename, uploader identity, MFI ID, total records, inserted count, updated count, skipped count, invalid count
- Every field-level change made via upsert must be recorded in the change log with before and after values
- Audit logs must be persisted and queryable

---

## Non-Functional Requirements

### NFR-01: Performance

- The system must process a file of up to 10,000 records within 30 seconds
- API responses for summary and risk report endpoints must return within 2 seconds for datasets up to 100,000 records
- Number format normalisation must not add more than 5% overhead to processing time

### NFR-02: Reliability

- The system must return consistent results for the same input file across multiple uploads
- Validation logic must be deterministic, the same record must always produce the same validation outcome
- In the event of a processing failure mid-batch, the system must not leave partial data in an inconsistent state — all writes within a processing chunk must be transactional

### NFR-03: Maintainability

- Validation rules must be defined in a single, central location so they can be updated without changing application logic in multiple places
- Per-MFI validation profiles must be stored as configuration data, not hardcoded in application logic
- The codebase must include inline documentation for all validation and normalisation functions

### NFR-04: Security

- File uploads must be scanned for type mismatch (e.g. a file named `.csv` that is actually an executable)
- The API must validate and sanitise all query parameters to prevent injection attacks
- Uploaded files must not be executed or evaluated — they must be treated as data only
- All API endpoints must require a valid token in the `Authorization` header

### NFR-05: Data Privacy and Encryption

- In compliance with Rwanda's Law No. 058/2021 on the Protection of Personal Data and Privacy, all personally identifiable information (PII) must be handled with care
- National ID numbers must be encrypted at rest in the database using AES-256 encryption
- National ID numbers must be masked in all API responses and logs (show only last 4 digits)
- No PII must appear in error messages returned to the client
- Encryption keys must be managed via environment variables and must never be committed to version control

### NFR-06: Scalability

- The application must be stateless so it can be horizontally scaled behind a load balancer
- Database queries must use indexed columns for filtering by batch ID, MFI ID, status, and branch
- Per-MFI data isolation must be enforced at the query level via `mfi_id` on all relevant tables

### NFR-07: Auditability

- Every upload, upsert action, validation result, and API access must be logged with a timestamp and the identity of the requester
- Logs must be structured (JSON format) to support future integration with log management tools

### NFR-08: Portability

- The application must be runnable via Docker with a single `docker compose up` command
- Setup must not require manual database initialisation steps beyond running the container

### NFR-08: Data Retention

- The system must retain upload batches, loan records, validation logs, and change logs in accordance with applicable regulatory requirements
- Rwanda's BNR (National Bank of Rwanda) may prescribe minimum retention periods for financial institution data, the exact rules are to be confirmed with a compliance specialist before production deployment
- For this prototype, no automatic deletion is implemented; data retention policy configuration is noted as a future enhancement

---

## Future Enhancements

| Feature | Priority | Notes |
|---|---|---|
| Per-MFI status enum configuration | High | Critical for institutions with non-standard loan statuses |
| Per-MFI branch code validation | High | Critical for institutions with defined branch code formats |
| Full identity provider integration (OAuth2 / SSO /JWT) | High | Replace static API keys with a proper auth system |
| Direct ADBANKING / Quantum API push | High | Complete the migration workflow end-to-end |
| Notification system | Medium | Email or webhook alert when batch processing completes |
| Data retention policy engine | Medium | Configurable retention rules aligned to BNR requirements |
| Multi-language error messages | Low | Kinyarwanda, French, English |

---

## Note and Assumptions

- The initial implementation targets loan transaction data for MFI clients of ADFINANCE
- The Rwanda 16-digit NID format is the standard for all client records in this version
- Currency is assumed to be RWF (Rwandan Franc) for all monetary fields in this version
- The system is an internal tool for ADFINANCE staff and MFI operations teams, it is not a public-facing application
- RBAC in this prototype uses static API keys configured via environment variables; a full identity provider is a future enhancement
- Data retention rules specific to BNR are to be confirmed before production deployment