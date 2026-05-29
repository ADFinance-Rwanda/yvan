# GitHub Assessment: Business Analyst + Developer Role

## Candidate Assessment Overview

This assessment is designed to evaluate the candidate's ability to work across both **Business Analyst** and **Developer** responsibilities.

The goal is to assess how the candidate understands business requirements, designs a practical solution, writes clean and maintainable code, documents decisions, tests their work, and uses AI tools responsibly.

The candidate should complete the assessment in a GitHub repository and push all work to the `main` branch.

---

## Assessment Scenario

ADFINANCE wants to build a small internal data-driven application that can ingest business or customer data, validate it, process it, and provide useful outputs for decision-making.

The candidate should act as both a **Business Analyst** and a **Developer**.

They are expected to:

- Understand the business problem
- Define requirements
- Create user stories
- Design a data model and process flow
- Build a working prototype
- Write tests
- Document setup and usage
- Explain how AI was used during the assignment

---

## Expected GitHub Submission

The candidate should create a GitHub repository and push the completed work to the `main` branch.

The repository should include:

1. Business analysis documentation
2. Functional and non-functional requirements
3. User stories
4. Data model
5. Architecture or process flow
6. Working backend or full-stack prototype
7. Sample data
8. Tests
9. Clear setup instructions
10. AI usage documentation

---

## Recommended Project Structure

```text
assessment-project/
├── README.md
├── docker-compose.yml
├── requirements.txt / package.json
├── app/
│   ├── main.py
│   ├── models.py
│   ├── database.py
│   ├── services/
│   └── routes/
├── tests/
│   └── test_validation.py
├── data/
│   └── sample_data.csv
├── docs/
│   ├── problem_statement.md
│   ├── requirements.md
│   ├── user_stories.md
│   ├── process_flow.md
│   ├── data_model.md
│   ├── architecture.md
│   └── AI_USAGE.md
└── .github/
    └── workflows/
        └── ci.yml
```

The structure does not need to be exactly the same, but the repository should be clear, organized, and easy to review.

---

## Functional Requirements

The application should include the following minimum functionality:

### 1. Data Ingestion

The system should allow sample business data to be uploaded or ingested.

The data can be provided as:

- CSV
- JSON
- Seed data
- API input

### 2. Data Validation

The system should validate the input data and identify common issues such as:

- Missing required fields
- Invalid values
- Duplicate records
- Incorrect data types
- Empty records

### 3. Data Processing

The system should process the data and generate useful business insights.

Examples include:

- Total number of records
- Total transaction value
- Average transaction value
- High-risk records
- Missing data summary
- Records grouped by status, category, customer, or region

### 4. API or Dashboard Output

The candidate should expose useful outputs through an API or simple dashboard.

Example API endpoints:

```text
POST /upload
GET /records
GET /summary
GET /risk-report
```

A simple dashboard using React, Streamlit, or another tool is optional but encouraged.

### 5. Error Handling

The application should provide clear error messages when something goes wrong.

Examples:

- Invalid file format
- Missing required fields
- Empty dataset
- Duplicate upload
- Server-side validation error

### 6. Tests

The candidate should include automated tests for the most important logic.

At minimum, tests should cover:

- Data validation
- Summary calculation
- API endpoint behavior
- Error handling

---

## Business Analysis Deliverables

The candidate should include a `/docs` folder with the following documents.

### 1. Problem Statement

The problem statement should explain:

- What problem is being solved
- Who the users are
- Why the solution is valuable
- What business outcome is expected

### 2. User Stories

The candidate should write user stories from the perspective of business users.

Example:

```text
As an operations manager, I want to upload transaction data so that I can identify trends, errors, and high-risk records.
```

Each user story should include acceptance criteria where possible.

### 3. Functional Requirements

The candidate should document what the system must do.

Examples:

- The system must allow data ingestion.
- The system must validate required fields.
- The system must generate a summary report.
- The system must expose the processed data through an API or dashboard.

### 4. Non-Functional Requirements

The candidate should document quality and operational expectations.

Examples:

- Security
- Data privacy
- Performance
- Scalability
- Maintainability
- Logging and auditability
- Reliability

### 5. Process Flow

The candidate should include a process flow diagram showing how data moves through the system.

This can be created using:

- Mermaid
- draw.io
- Markdown diagram
- Image export

Example flow:

```text
User uploads data
      ↓
System validates file
      ↓
Invalid records are rejected or flagged
      ↓
Valid records are processed
      ↓
Summary and risk report are generated
      ↓
User views results through API or dashboard
```

### 6. Data Model

The candidate should define the key entities, fields, and relationships.

Example entities:

- Customer
- Transaction
- RiskScore
- Report
- UploadBatch

### 7. Assumptions and Open Questions

The candidate should document assumptions and questions they would ask stakeholders before production implementation.

This is important for evaluating business analysis maturity.

---

## Technical Requirements

The candidate may choose their preferred technology stack.

Recommended options:

- Python with FastAPI
- Node.js with Express
- React for frontend, optional
- Streamlit for dashboard, optional
- SQLite or PostgreSQL for database
- Docker, optional but encouraged

The application should be simple enough to review but complete enough to demonstrate real skill.

---

## AI Usage Requirement

The candidate must include a file called:

```text
/docs/AI_USAGE.md
```

This file should clearly explain how AI tools were used during the assessment.

The candidate should document:

1. Which AI tools were used
2. What prompts were used
3. Which parts of the work AI helped with
4. Which AI suggestions were accepted
5. Which AI suggestions were rejected and why
6. What was manually reviewed or changed
7. How the candidate validated AI-generated output
8. Risks of using AI in this project
9. How they ensured the final work reflects their own understanding

The goal is not to prevent AI usage. The goal is to assess whether the candidate uses AI responsibly, critically, and professionally.

---

## README Requirements for Candidate Repository

The candidate's own README should include:

- Project overview
- Business context
- Features
- Technology stack
- Setup instructions
- How to run the application
- How to run tests
- API documentation or dashboard instructions
- Known limitations
- Future improvements
- AI usage summary

The reviewer should be able to run the project without needing additional explanations.

Example setup instructions:

```bash
git clone <repository-url>
cd assessment-project
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Or, if Docker is used:

```bash
git clone <repository-url>
cd assessment-project
docker compose up
```

---

## Evaluation Criteria

The assessment should be scored out of 100 points.

| Area | Weight |
|---|---:|
| Business understanding and requirements | 20 |
| User stories and process thinking | 10 |
| Architecture and data model | 15 |
| Code quality and project structure | 15 |
| Working functionality | 15 |
| Testing and validation | 10 |
| Documentation quality | 10 |
| Responsible AI usage | 5 |
| **Total** | **100** |

---

## What Good Looks Like

A strong submission should show:

- Clear business understanding
- Good assumptions and stakeholder questions
- Practical requirements
- Clean project structure
- Working functionality
- Good API or dashboard design
- Clear validation logic
- Meaningful tests
- Simple and useful documentation
- Honest AI usage explanation
- Good understanding of trade-offs and limitations

---

## Red Flags

Watch for the following issues during review:

- No clear requirements or assumptions
- Code works but business logic is weak
- No tests
- Poor README
- Over-engineered solution with little business value
- Vague or dishonest AI usage explanation
- All commits done at once with no development trail
- Candidate cannot explain their own code
- Candidate cannot explain design decisions
- Candidate cannot explain what AI generated versus what they changed

---

## Suggested Instructions to Send to Candidate

```text
Hi Yvan,

As the next step in our process, we would like you to complete a GitHub-based assessment.

Please create a public or private GitHub repository and push your work to the main branch. The goal is to assess your Business Analyst skills, development ability, architecture thinking, documentation quality, testing discipline, and how you use AI tools responsibly.

Assessment:
Build a small data-driven business application. The system should allow ingestion of sample business data, validate it, process it, and expose useful outputs through an API or simple dashboard.

Please include:

1. Business analysis documentation
2. Functional and non-functional requirements
3. User stories
4. Data model
5. Architecture or process flow
6. Working backend or full-stack prototype
7. Sample data
8. Tests
9. Clear setup instructions
10. A document explaining how you used AI during the assignment

Please include an AI_USAGE.md file explaining:

- Which AI tools you used
- What prompts you used
- Which parts AI helped with
- What you reviewed, changed, or rejected
- How you validated the AI-generated output
- Risks of using AI in this project

You may use Python, JavaScript, or another stack you are comfortable with. We prefer clean structure, clear reasoning, and working functionality over unnecessary complexity.

Please complete the assessment within 3 to 5 days and share the GitHub repository link when ready.

Best regards,
ADFINANCE Hiring Team
```

---

## Reviewer Checklist

Use this checklist when reviewing the repository.

### Business Analysis

- [ ] Problem statement is clear
- [ ] Users are identified
- [ ] Business value is explained
- [ ] User stories are practical
- [ ] Acceptance criteria are included
- [ ] Functional requirements are complete
- [ ] Non-functional requirements are included
- [ ] Assumptions are documented
- [ ] Open questions are thoughtful

### Architecture

- [ ] Architecture is easy to understand
- [ ] Data flow is documented
- [ ] Data model is clear
- [ ] Integration points are explained
- [ ] Trade-offs are documented
- [ ] Design is not over-engineered

### Development

- [ ] Application runs successfully
- [ ] Setup instructions are clear
- [ ] Code structure is clean
- [ ] Main features work
- [ ] Validation logic is implemented
- [ ] Error handling is present
- [ ] Tests are included
- [ ] API or dashboard is usable

### AI Usage

- [ ] AI tools are disclosed
- [ ] Prompts are documented
- [ ] AI-generated work is reviewed
- [ ] Candidate explains what was changed manually
- [ ] Candidate identifies AI risks
- [ ] Candidate validates AI output

---

## Follow-Up Interview Questions

After reviewing the assessment, ask the candidate questions such as:

1. What business problem were you solving?
2. What assumptions did you make?
3. What questions would you ask stakeholders before production release?
4. Why did you choose this architecture?
5. How would you scale this system?
6. How would you secure sensitive customer data?
7. What parts of the code are most important?
8. What tests did you write and why?
9. What did AI help you with?
10. What AI suggestions did you reject?
11. How did you validate the correctness of the AI-generated output?
12. What would you improve if you had more time?

---

## Final Notes

This assessment is intentionally designed to test both business and technical thinking.

A good candidate should not only build something that works, but should also explain why it was built that way, what trade-offs were made, what risks exist, and how the solution could evolve in a real business environment.
