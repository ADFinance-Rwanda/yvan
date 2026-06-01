# Problem Statement

## Background

ADFINANCE is a Rwandan fintech software company that builds and sells core banking, mobile banking, internet banking, USSD banking, and ERP solutions to microfinance institutions (MFIs) and other financial organisations. Their flagship products include ADBANKING (an established core banking system), Quantum (a next-generation core banking platform), and an ODOO-based ERP integrated with RRA's VSDC for tax compliance.

A critical and recurring challenge in ADFINANCE's operations is **data migration and client onboarding**. When a new MFI client is onboarded onto ADBANKING or Quantum, large volumes of historical data such as: client records, loan accounts, disbursements, repayment schedules. These must be imported from the MFI's previous system or spreadsheets into the new platform. This data is almost never clean, consistent, or formatted to the system's expectations.

---

## The Problem

Microfinance institutions migrating onto ADBANKING or Quantum regularly submit bulk data files containing:

- Duplicate client records or loan accounts
- Invalid or incorrectly formatted national ID numbers
- Missing required fields such as loan amounts, due dates, or branch codes
- Incorrect status values that do not match the system's expected enumerations
- Negative or zero loan amounts
- Repayment amounts that exceed the outstanding loan balance
- Numbers formatted inconsistently, some MFIs use `500,000`, others `500.000`, others `RWF 500 000`
- Column names that differ from institution to institution, one MFI calls it `client_name`, another `Full Name`, another `Nom du Client`

When this dirty data enters the core banking system, it causes **reconciliation failures, compliance gaps, incorrect portfolio reports, and support escalations** that are expensive and time-consuming to resolve after the fact.

Additionally, data migration is rarely a one-time event. MFIs frequently correct and resubmit files after initial validation feedback. Without intelligent handling of re-uploads, every resubmission risks creating duplicates or overwriting good data with stale values.

Currently, ADFINANCE Account Managers and MFI operations staff handle data validation manually using spreadsheets. There is **no standardised tool, no audit trail, and no consistent validation logic** across onboarding engagements. Each migration is handled differently, leading to inconsistent outcomes and repeated errors.

---

## Who the Users Are

| User | Role |
|---|---|
| MFI Operations Manager | Uploads bulk loan and client data on behalf of their institution. Needs clear feedback on what was accepted, rejected, and why, and the ability to download a corrected file to fix and re-upload. |
| ADFINANCE Account Manager | Manages MFI client onboarding and data migration. Needs to oversee the validation process, access data for any assigned MFI, and produce risk reports before pushing data to production. |
| ADFINANCE Support Engineer | Investigates data quality issues after migration. Needs read-only access to historical upload logs, validation results, and field-level change history to trace the source of problems. |

---

## Why the Solution Is Valuable

A dedicated data validation and ingestion tool:

- Catches errors before they reach the core banking system
- Accepts files in each MFI's own column format through a field mapping feature, removing the need for MFIs to reformat their data
- Normalises inconsistent number formats automatically so that `500,000` and `500 000 RWF` are treated as the same value
- Handles re-uploads intelligently through smart upsert logic; inserting new records, updating changed records, and skipping unchanged ones, eliminating duplicate risk
- Maintains a field-level change log so every modification to a loan record is traceable
- Provides a rejected records export so MFI staff can fix errors in their spreadsheet and re-upload without manually hunting for failed rows
- Creates a consistent, auditable record of every upload, validation result, and data change
- Protects personally identifiable information in compliance with Rwanda's Law No. 058/2021 on the Protection of Personal Data and Privacy** through encryption at rest and NID masking in all outputs
- Enforces role-based access control at the API level so each MFI can only access their own data
- Shortens onboarding time and reduces post-migration support tickets
- Gives ADFINANCE a reusable internal tool that can eventually be packaged as part of their standard onboarding service

---

## Expected Business Outcome

- Faster and more reliable MFI client onboarding onto ADBANKING and Quantum
- Fewer data-related support escalations post-migration
- A standardised, auditable data validation and migration process across all onboarding engagements
- Demonstrable compliance with Rwanda's data protection legislation
- A foundation for a productised data quality service that ADFINANCE can offer to clients as part of their onboarding package
