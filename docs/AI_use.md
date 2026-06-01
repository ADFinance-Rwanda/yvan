# AI Usage

## Tools Used

Claude (Anthropic) — used as a drafting and rendering assistant throughout the assessment.

---

## How I Used Claude

Claude acted as an execution tool for decisions and logic I had already formed. I drove every requirement, process, and architectural decision. Claude's role was to help me write faster, structure documentation, and render diagrams drafts not to define what the system should do.

---

## My Contributions

### Business context and domain knowledge
I provided all domain-specific information from the start: ADFINANCE's actual product portfolio (ADBANKING, Quantum, ODOO/VSDC ERP, mobile banking, USSD, internet banking), the Rwanda 16-digit NID format, the correct loan types (Personal, Group, Mortgage, SME), and the relevance of Rwanda's Law No. 058/2021 on data protection. I also corrected Claude's initial assumption that ADFINANCE was a bank, it is a fintech software company that sells banking infrastructure to MFIs.

### Requirements and process definition
I brought a clear set of real-world requirements that Claude had not suggested:
- **Field mapping** — each MFI uses different column names; the system must let users link their columns to system fields
- **Smart upsert** — re-uploads should insert new records, update changed ones, and skip identical ones rather than rejecting duplicates
- **Partial upload recovery** — large file failures should not require a full re-upload
- **Rejected records export** — users need to download failed rows with error reasons to fix and re-upload
- **Number format normalisation** — MFIs format numbers differently; the system must normalise before validating
- **Per-MFI validation profiles** — different institutions may have different allowed values
- **RBAC at API level** — access control without a frontend
- **Data encryption tied to Rwanda's data protection law**
- **Data retention as a future item** — I explicitly flagged that BNR rules were unknown and should not be fabricated

### Process flow authorship
I wrote the full data flow logic myself — every step, every branch, every decision point — and asked Claude to render it as a diagram. The thinking behind the flow is mine. Claude produced the documentation and a draft diagram, that I had to change and edit in draw.io.

### Diagram content
I defined what the sequence diagram and architecture diagram should contain. Claude produced the documentation based on my direction and a draft diagram, that I had to change and edit in draw.io. .

### Architecture correction
Claude's first architecture proposal was monolithic. I rejected it and reprompted with explicit requirements for a layered structure separating routes, services, and data concerns with an explanation. The final structure reflects my direction.

### Normalisation separation
Claude initially mixed normalisation logic inside the validation service. I identified this as a separation of concerns issue and moved it into a dedicated module so that number cleaning and business rule validation remained independent and testable.

### Scoping decisions
I decided what was in scope versus future enhancement: no frontend, static API keys for the prototype, no task queue, no direct ADBANKING integration. These were deliberate trade-offs to keep the prototype honest and reviewable.

### Docker and environment debugging
The toughest technical challenge was the SQLite environment. Dependency and build problems caused Docker to fail. I diagnosed the issue — `python-multipart` was missing and the app layout was incorrectly structured — and resolved both before the container ran correctly.

---

## What Claude Helped With

- Drafting and structuring documentation based on requirements and context I provided
- Code scaffolding for FastAPI boilerplate, SQLAlchemy models, and Pydantic schemas
- Generating initial test cases which I reviewed and extended for edge cases

---

## What I Validated and Changed

- Corrected the Rwanda NID regex after it failed on certain valid ID ranges
- Changed the summary endpoint from aggregating all batches by default to per-batch — more useful for the actual use case
- Replaced JSON string comparison in the upsert with field-by-field comparison to produce accurate per-field changelog entries
- Reviewed all validation rules against realistic loan data and edge cases before finalising

---

## Risks Acknowledged

Using AI for scaffolding risks accepting plausible but incorrect logic. I mitigated this by treating all Claude output as a first draft, reviewing the documentation, analysing the proposed approach, testing validation rules with sample data, and making corrections where needed. The system design, business logic, and all domain decisions are mine.