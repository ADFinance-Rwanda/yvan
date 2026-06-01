# User Stories

## Personas

- **MFI Operations Manager:** operations staff at a microfinance institution using ADBANKING or Quantum
- **ADFINANCE Account Manager:** ADFINANCE team member managing MFI client onboarding and data migration
- **ADFINANCE Support Engineer:** internal ADFINANCE team member investigating data quality issues post go-live

---

## Epic 1: Data Upload

### US-01
**As an MFI operations manager**, I want to upload a CSV or JSON file of loan records so that I can submit our data for validation before it is imported into ADBANKING.

**Acceptance criteria:**
- I can submit a CSV or JSON file via the upload endpoint
- The system should be able to differentiate uploaded batches.
- If the file format is not supported, the system give a clear error message specifying accepted formats
- If the file is empty or has no data rows, the system rejects it with a specific message
- If the file is missing required mapped fields, the system lists which fields are not covered

---

### US-02
**As an ADFINANCE Account Manager**, I want the system to detect if I upload the same file twice so that I do not accidentally create duplicate records in the database.

**Acceptance criteria:**
- If I upload a file with identical content to a previously uploaded file, the system returns a warning with the original batch ID
- The duplicate check is based on file content, not filename

---

### US-03
**As an MFI operations manager**, I want the system to resume a failed upload from where it stopped so that I do not have to re-upload and reprocess an entire large file after a server interruption.

**Acceptance criteria:**
- If processing fails mid-batch, the batch is marked as `interrupted` and the last successfully processed row number is recorded
- I can reuploading the document or resume to continue processing from the next unprocessed row
- Records already processed before the interruption are not reprocessed or duplicated
- If the batch cannot be resumed (e.g. file is no longer available), the system returns a clear error and prompt the me to reupload the file

---

## Epic 2: Field Mapping

### US-04
**As an MFI operations manager**, I want to map my spreadsheet's column headers to the system's expected fields so that I do not have to rename my columns every time I prepare a file for upload.

**Acceptance criteria:**
- After upload, the system returns the list of column headers it detected in my file
- I can submit a mapping that links each of my column names to the correct system field
- If my column names already match the system field names exactly, mapping is skipped automatically
- The system validates that all required fields are covered before allowing me to proceed
- If any required field is not mapped, the system lists the missing ones

---

### US-05
**As an MFI operations manager**, I want the system to remember my field mapping so that I do not have to re-map columns every time I upload a new file.

**Acceptance criteria:**
- I can save a field mapping associated with my MFI
- On subsequent uploads, the saved mapping is applied automatically
- I can update the saved mapping if my spreadsheet format changes

---

## Epic 3: Data Validation

### US-06
**As an MFI operations manager**, I want the system to validate each record in my uploaded file so that I know exactly which rows have errors and what needs to be fixed before re-uploading.

**Acceptance criteria:**
- After upload, I can retrieve a validation log for my batch showing every row that failed validation
- Each error entry shows the row number, the field that failed, and the reason for failure
- Valid records and invalid records are clearly separated in the response
- The system does not stop at the first error, it processes all rows and reports all issues

---

### US-07
**As an MFI operations manager**, I want the system to accept numbers in the format my team uses so that I do not have to reformat every amount column before uploading.

**Acceptance criteria:**
- Values like `500,000`, `500.000`, `RWF 500,000`, and `500 000` are all normalised to `500000` before validation
- If a value cannot be normalised into a valid number after stripping known formatting, it is flagged as a validation error with a clear message
- The normalisation step is transparent — I can see in the validation log whether a value was normalised or rejected

---

### US-08
**As an MFI operations manager**, I want the system to check that national ID numbers are in the correct 16-digit Rwanda format so that we catch data entry errors before they cause compliance issues.

**Acceptance criteria:**
- Any record with a national ID that is not exactly 16 digits is flagged as invalid
- The validation log shows the row number and a message indicating the NID format error
- National IDs are masked in all API responses (only last 4 digits visible)

---

## Epic 4: Smart Upsert

### US-09
**As an ADFINANCE Account Manager**, I want the system to automatically insert new records, update changed records, and skip unchanged records so that I can re-upload a corrected file without creating duplicates or losing previous data.

**Acceptance criteria:**
- Records with a loan account that does not exist in the database are inserted
- Records with a loan account that already exists and whose data is 100% identical are skipped and logged as `no_change`
- Records with a loan account that already exists but with one or more changed fields are updated, and the change is logged with the previous value, new value, field name, and timestamp
- The batch summary shows separate counts for inserted, updated, skipped, and invalid records

---

### US-10
**As an ADFINANCE Support Engineer**, I want to view the full change history for a specific loan account so that I can trace how and when its data was modified across multiple uploads.

**Acceptance criteria:**
- `GET /changelog/{loan_account}` returns a list of all changes made to that record across all batches
- Each entry shows the field changed, the value before, the value after, the batch ID, and the timestamp
- The endpoint is accessible to support engineers in read-only mode

---

## Epic 5: Reporting and Export

### US-11
**As an MFI operations manager**, I want to see a summary of my uploaded batch so that I can quickly understand the overall quality and outcome of the data I submitted.

**Acceptance criteria:**
- The summary endpoint returns total records, inserted count, updated count, skipped count, invalid count, total disbursed amount, and average disbursed amount for a given batch
- The summary includes a breakdown of records by status, branch, and loan type

---

### US-12
**As an ADFINANCE Account Manager**, I want to generate a risk report from the uploaded data so that I can identify high-risk loan accounts before they are imported into the core banking system.

**Acceptance criteria:**
- The risk report lists all records flagged as high risk (Defaulted) or medium risk (Pending with overdue date)
- Each entry shows the loan account, client name, disbursed amount, status, and risk flag
- The report can be filtered by risk level

---

### US-13
**As an MFI operations manager**, I want to download a file of all the rows that failed validation so that I can open it in my spreadsheet, fix the errors, and re-upload without searching manually for which rows were rejected.

**Acceptance criteria:**
- `GET /export/rejected/{batch_id}` returns a downloadable CSV file
- The file includes all original columns plus an `error_reason` column listing all validation errors for that row
- The file preserves original row numbers from the uploaded file
- The filename follows the pattern `rejected_{batch_id}_{timestamp}.csv`

---

### US-14
**As an ADFINANCE Support Engineer**, I want to view a history of all upload batches so that I can trace when a specific dataset was uploaded and what the outcome was.

**Acceptance criteria:**
- The batches endpoint returns a list of all uploads with batch ID, MFI ID, filename, upload timestamp, total records, inserted, updated, skipped, and invalid counts
- I can retrieve the full validation log for any historical batch

---

## Epic 6: Access Control

### US-15
**As an ADFINANCE Account Manager**, I want each MFI user to only be able to see their own institution's data so that one MFI cannot access another MFI's loan records.

**Acceptance criteria:**
- API requests from an `mfi_user` token are automatically scoped to that user's MFI
- Attempts to access another MFI's batch or records return HTTP 403
- ADFINANCE Account Managers can access data for any MFI they are assigned to
- Support Engineers have read-only access across all MFIs

---

## Epic 7: Future Enhancements (not in this assesment)

| Story | Description |
|---|---|
| US-16 | As an admin, I want to configure allowed status values per MFI so that institutions with non-standard statuses are supported |
| US-17 | As an admin, I want to configure branch code validation rules per MFI so that branch identifiers are validated against each institution's actual structure |
| US-18 | As an MFI operations manager, I want to receive an email notification when my batch has finished processing so that I do not have to poll the API |
| US-19 | As an ADFINANCE Account Manager, I want to push validated records directly to ADBANKING via API so that I can complete the migration in one workflow |
| US-20 | As an admin, I want to configure data retention policies per MFI so that records are archived or deleted in line with BNR requirements |