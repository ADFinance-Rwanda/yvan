# Service helpers for field mapping and mapping persistence.

from typing import Dict, Optional

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import REQUIRED_SYSTEM_FIELDS
from app.models import FieldMapping


def mapping_is_complete(mapping: Dict[str, str]) -> bool:
    return set(REQUIRED_SYSTEM_FIELDS).issubset(set(mapping.values()))


def build_identity_mapping(headers: list[str]) -> Dict[str, str]:
    return {header: header for header in headers if header in REQUIRED_SYSTEM_FIELDS}


def apply_field_mapping(raw_row: dict, mapping: Dict[str, str]) -> dict:
    mapped = {}
    for source_name, target_name in mapping.items():
        mapped[target_name] = raw_row.get(source_name, "")
    return mapped


def get_saved_mapping(db: Session, mfi_id: str) -> Optional[FieldMapping]:
    statement = select(FieldMapping).where(FieldMapping.mfi_id == mfi_id).order_by(FieldMapping.updated_at.desc())
    return db.execute(statement).scalars().first()


def create_or_update_mapping(db: Session, mfi_id: str, mapping: dict) -> FieldMapping:
    if not mapping_is_complete(mapping):
        raise HTTPException(status_code=400, detail="Mapping must include all required system fields")

    existing = get_saved_mapping(db, mfi_id)
    if existing is None:
        new_mapping = FieldMapping(mfi_id=mfi_id, mapping=mapping)
        db.add(new_mapping)
        db.commit()
        db.refresh(new_mapping)
        return new_mapping

    existing.mapping = mapping
    db.add(existing)
    db.commit()
    db.refresh(existing)
    return existing
