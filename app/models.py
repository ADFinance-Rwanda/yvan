# Data model definitions for MFIs, batches, records, validation, and changelog data.
import datetime
import uuid

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship

from app.database import Base


def new_uuid() -> str:
    return str(uuid.uuid4())


class MFIClient(Base):
    __tablename__ = "mfi_clients"

    id = Column(String(36), primary_key=True, default=new_uuid)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), unique=True, nullable=False)
    country = Column(String(50), nullable=False, default="Rwanda")
    is_active = Column(Boolean, nullable=False, default=True)
    validation_profile = Column(JSON, nullable=False, default={
        "status": ["Active", "Defaulted", "Closed", "Pending"],
        "loan_type": ["Personal", "Group", "Mortgage", "SME"],
    })
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    field_mappings = relationship("FieldMapping", back_populates="mfi", cascade="all, delete-orphan")
    upload_batches = relationship("UploadBatch", back_populates="mfi", cascade="all, delete-orphan")


class FieldMapping(Base):
    __tablename__ = "field_mappings"

    id = Column(String(36), primary_key=True, default=new_uuid)
    mfi_id = Column(String(36), ForeignKey("mfi_clients.id"), nullable=False)
    mapping = Column(JSON, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    mfi = relationship("MFIClient", back_populates="field_mappings")


class UploadBatch(Base):
    __tablename__ = "upload_batches"

    id = Column(String(36), primary_key=True, default=new_uuid)
    mfi_id = Column(String(36), ForeignKey("mfi_clients.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_hash = Column(String(64), nullable=False, index=True)
    uploaded_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    uploaded_by = Column(String(100), nullable=True)
    status = Column(String(50), nullable=False, default="pending")
    last_processed_row = Column(Integer, nullable=True)
    file_content = Column(LargeBinary, nullable=False)
    total_records = Column(Integer, nullable=False, default=0)
    inserted_count = Column(Integer, nullable=False, default=0)
    updated_count = Column(Integer, nullable=False, default=0)
    skipped_count = Column(Integer, nullable=False, default=0)
    invalid_count = Column(Integer, nullable=False, default=0)
    total_disbursed = Column(Numeric(15, 2), nullable=False, default=0)
    avg_disbursed = Column(Numeric(15, 2), nullable=False, default=0)

    mfi = relationship("MFIClient", back_populates="upload_batches")
    validation_errors = relationship("ValidationError", back_populates="batch", cascade="all, delete-orphan")
    loan_records = relationship("LoanRecord", back_populates="batch", cascade="all, delete-orphan")


class LoanRecord(Base):
    __tablename__ = "loan_records"

    id = Column(String(36), primary_key=True, default=new_uuid)
    mfi_id = Column(String(36), ForeignKey("mfi_clients.id"), nullable=False, index=True)
    batch_id = Column(String(36), ForeignKey("upload_batches.id"), nullable=False, index=True)
    client_id = Column(String(50), nullable=False)
    client_name = Column(String(200), nullable=False)
    national_id = Column(LargeBinary, nullable=False)
    loan_account = Column(String(50), nullable=False, index=True)
    loan_type = Column(String(50), nullable=False)
    disbursed_amount = Column(Numeric(15, 2), nullable=False)
    repayment_amount = Column(Numeric(15, 2), nullable=False)
    due_date = Column(Date, nullable=False)
    status = Column(String(50), nullable=False)
    branch = Column(String(100), nullable=False)
    loan_officer = Column(String(200), nullable=False)
    risk_flag = Column(String(20), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    batch = relationship("UploadBatch", back_populates="loan_records")
    changelog = relationship("RecordChangelog", back_populates="loan_record", cascade="all, delete-orphan")


class ValidationError(Base):
    __tablename__ = "validation_errors"

    id = Column(String(36), primary_key=True, default=new_uuid)
    batch_id = Column(String(36), ForeignKey("upload_batches.id"), nullable=False, index=True)
    row_number = Column(Integer, nullable=False)
    field_name = Column(String(100), nullable=False)
    error_code = Column(String(50), nullable=False)
    error_message = Column(String(500), nullable=False)
    raw_value = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)

    batch = relationship("UploadBatch", back_populates="validation_errors")


class RecordChangelog(Base):
    __tablename__ = "record_changelog"

    id = Column(String(36), primary_key=True, default=new_uuid)
    loan_record_id = Column(String(36), ForeignKey("loan_records.id"), nullable=False, index=True)
    loan_account = Column(String(50), nullable=False, index=True)
    batch_id = Column(String(36), ForeignKey("upload_batches.id"), nullable=False, index=True)
    field_name = Column(String(100), nullable=False)
    previous_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    changed_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    changed_by = Column(String(100), nullable=True)

    loan_record = relationship("LoanRecord", back_populates="changelog")
