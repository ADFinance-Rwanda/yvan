import base64
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

db_path = os.path.join(os.path.dirname(__file__), "test_app.db")
if os.path.exists(db_path):
    os.remove(db_path)

os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
os.environ["API_KEYS"] = "mfi_token:mfi_user:mfi_1,manager_token:account_manager:*,support_token:support_engineer:*"
os.environ["ENCRYPTION_KEY"] = base64.urlsafe_b64encode(b"test-encryption-key-32-bytes-long!").decode("utf-8")

from fastapi.testclient import TestClient

from app.main import app
from app.database import Base, SessionLocal, engine
from app.services import initialise_default_mfi

Base.metadata.create_all(bind=engine)
with SessionLocal() as session:
    initialise_default_mfi(session)
client = TestClient(app)
AUTH_HEADER = {"Authorization": "Bearer mfi_token"}
MANAGER_HEADER = {"Authorization": "Bearer manager_token"}
SUPPORT_HEADER = {"Authorization": "Bearer support_token"}

# Basic health check endpoint ensures the app is running and startup seeding completed.
def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_upload_csv_with_exact_headers():
    payload = (
        "client_id,client_name,national_id,loan_account,loan_type,disbursed_amount,"
        "repayment_amount,due_date,status,branch,loan_officer\n"
        "C001,John Doe,1234567890123456,LA001,Personal,500000,250000,2025-12-31,Active,Branch A,Officer A\n"
    )

    response = client.post(
        "/upload",
        data={"mfi_id": "mfi_1"},
        files={"file": ("sample.csv", payload, "text/csv")},
        headers=AUTH_HEADER,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["summary"]["inserted_count"] == 1
    assert body["summary"]["invalid_count"] == 0


def test_upload_rejects_invalid_nid():
    payload = (
        "client_id,client_name,national_id,loan_account,loan_type,disbursed_amount,"
        "repayment_amount,due_date,status,branch,loan_officer\n"
        "C002,Jane Doe,12345,LA002,Personal,350000,175000,2025-12-31,Active,Branch A,Officer B\n"
    )

    response = client.post(
        "/upload",
        data={"mfi_id": "mfi_1"},
        files={"file": ("invalid.csv", payload, "text/csv")},
        headers=AUTH_HEADER,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "completed"
    assert body["summary"]["inserted_count"] == 0
    assert body["summary"]["invalid_count"] == 1


def test_duplicate_file_upload_returns_conflict():
    payload = (
        "client_id,client_name,national_id,loan_account,loan_type,disbursed_amount,"
        "repayment_amount,due_date,status,branch,loan_officer\n"
        "C003,Bob Smith,1234567890123456,LA003,Personal,450000,225000,2025-12-31,Active,Branch A,Officer C\n"
    )

    first = client.post(
        "/upload",
        data={"mfi_id": "mfi_1"},
        files={"file": ("repeat.csv", payload, "text/csv")},
        headers=AUTH_HEADER,
    )
    assert first.status_code == 200

    second = client.post(
        "/upload",
        data={"mfi_id": "mfi_1"},
        files={"file": ("repeat.csv", payload, "text/csv")},
        headers=AUTH_HEADER,
    )
    assert second.status_code == 409
    assert second.json()["detail"]["error_code"] == "DUPLICATE_FILE"


# Verify file mapping can be saved and pending-mapping batches will continue processing.
def test_upload_with_mapping_then_process():
    payload = (
        "client_name,name,unique_nid,loan_number,loan_type,disbursed_amount,"
        "repayment_amount,due_date,status,branch,loan_officer\n"
        "C004,Alan Turing,1234567890123456,LA004,Personal,600000,300000,2025-12-31,Active,Branch B,Officer D\n"
    )

    upload_response = client.post(
        "/upload",
        data={"mfi_id": "mfi_1"},
        files={"file": ("mapped.csv", payload, "text/csv")},
        headers=AUTH_HEADER,
    )
    assert upload_response.status_code == 200
    body = upload_response.json()
    assert body["status"] == "pending_mapping"
    assert body["needs_mapping"] is True
    batch_id = body["batch_id"]

    mapping_response = client.post(
        "/mappings",
        headers=AUTH_HEADER,
        json={
            "mfi_id": "mfi_1",
            "batch_id": batch_id,
            "mapping": {
                "client_name": "client_name",
                "name": "client_id",
                "unique_nid": "national_id",
                "loan_number": "loan_account",
                "loan_type": "loan_type",
                "disbursed_amount": "disbursed_amount",
                "repayment_amount": "repayment_amount",
                "due_date": "due_date",
                "status": "status",
                "branch": "branch",
                "loan_officer": "loan_officer",
            },
        },
    )
    assert mapping_response.status_code == 200
    summary_response = client.get(f"/summary/{batch_id}", headers=AUTH_HEADER)
    assert summary_response.status_code == 200
    assert summary_response.json()["inserted_count"] == 1


# Verify validation log retrieval after a failed upload.
def test_validation_log_returns_error_entries():
    payload = (
        "client_id,client_name,national_id,loan_account,loan_type,disbursed_amount,"
        "repayment_amount,due_date,status,branch,loan_officer\n"
        "C005,Faulty User,0000,LA005,Personal,200000,100000,2025-12-31,Active,Branch C,Officer E\n"
    )

    upload_response = client.post(
        "/upload",
        data={"mfi_id": "mfi_1"},
        files={"file": ("bad_nid.csv", payload, "text/csv")},
        headers=AUTH_HEADER,
    )
    assert upload_response.status_code == 200
    batch_id = upload_response.json()["batch_id"]

    log_response = client.get(f"/validation-log/{batch_id}", headers=AUTH_HEADER)
    assert log_response.status_code == 200
    assert len(log_response.json()["errors"]) >= 1


# Verify records endpoint returns masked national IDs for read access.
def test_records_endpoint_masks_national_id():
    payload = (
        "client_id,client_name,national_id,loan_account,loan_type,disbursed_amount,"
        "repayment_amount,due_date,status,branch,loan_officer\n"
        "C006,Masked User,1234567890123456,LA006,Personal,700000,350000,2025-12-31,Active,Branch D,Officer F\n"
    )

    upload_response = client.post(
        "/upload",
        data={"mfi_id": "mfi_1"},
        files={"file": ("masked.csv", payload, "text/csv")},
        headers=AUTH_HEADER,
    )
    assert upload_response.status_code == 200
    batch_id = upload_response.json()["batch_id"]

    records_response = client.get(f"/records/{batch_id}", headers=AUTH_HEADER)
    assert records_response.status_code == 200
    record = records_response.json()["records"][0]
    assert record["national_id"].endswith("3456")
    assert "****" in record["national_id"]


# Verify risk-report returns flagged records for defaulted status.
def test_risk_report_includes_high_risk_records():
    payload = (
        "client_id,client_name,national_id,loan_account,loan_type,disbursed_amount,"
        "repayment_amount,due_date,status,branch,loan_officer\n"
        "C007,Risk User,1234567890123456,LA007,Personal,800000,400000,2024-01-01,Defaulted,Branch E,Officer G\n"
    )

    upload_response = client.post(
        "/upload",
        data={"mfi_id": "mfi_1"},
        files={"file": ("risk.csv", payload, "text/csv")},
        headers=AUTH_HEADER,
    )
    assert upload_response.status_code == 200

    risk_response = client.get("/risk-report", headers=AUTH_HEADER)
    assert risk_response.status_code == 200
    assert any(record["risk_flag"] == "High" for record in risk_response.json())
