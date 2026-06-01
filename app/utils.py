# Common utility helpers for parsing, validation, and encryption.

import csv
import hashlib
import json
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Tuple
import base64

from cryptography.fernet import Fernet

from app.config import MAX_UPLOAD_SIZE_BYTES, REQUIRED_SYSTEM_FIELDS


def calculate_file_hash(content: bytes) -> str:
    # Return a stable SHA-256 hash of uploaded file bytes.
    return hashlib.sha256(content).hexdigest()


def check_file_size(content: bytes) -> None:
    # Reject uploads above the configured maximum size.
    if len(content) > MAX_UPLOAD_SIZE_BYTES:
        raise ValueError(f"File exceeds maximum size of {MAX_UPLOAD_SIZE_BYTES} bytes")


def parse_csv(content: bytes) -> Tuple[List[str], List[Dict[str, Any]]]:
    # Parse CSV content and return headers plus row dictionaries.
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("The file must be UTF-8 encoded") from exc

    reader = csv.DictReader(text.splitlines())
    rows = [row for row in reader if any(value.strip() for value in row.values())]
    return reader.fieldnames or [], rows


def parse_json(content: bytes) -> Tuple[List[str], List[Dict[str, Any]]]:
    # Parse JSON content and return field names plus row dictionaries.
    try:
        payload = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("Uploaded JSON must be valid") from exc

    if isinstance(payload, dict):
        if "rows" in payload and isinstance(payload["rows"], list):
            items = payload["rows"]
        else:
            raise ValueError("JSON upload must contain a top-level array or a `rows` field")
    elif isinstance(payload, list):
        items = payload
    else:
        raise ValueError("Uploaded JSON must contain an array of records")

    if not items:
        return [], []

    if not all(isinstance(row, dict) for row in items):
        raise ValueError("Each JSON record must be an object")

    fieldnames = list({key for row in items for key in row.keys()})
    return fieldnames, items


def mask_nid(value: str) -> str:
    # Mask all but the last four digits of a national ID.
    if not value or len(value) < 4:
        return "****"
    visible = value[-4:]
    return "*" * (len(value) - 4) + visible


def headers_match_system_fields(headers: List[str]) -> bool:
    # Check whether uploaded headers already match the expected system fields.
    normalized = {header.strip() for header in headers if header}
    return set(REQUIRED_SYSTEM_FIELDS).issubset(normalized)


def _base64_key(raw_value: str) -> str:
    # Create a Fernet-compatible base64 key from a raw string.
    value = raw_value.encode("utf-8")
    if len(value) < 32:
        value = value.ljust(32, b"0")
    else:
        value = value[:32]
    return base64.urlsafe_b64encode(value).decode("utf-8")


def build_fernet(key: str) -> Fernet:
    # Build a Fernet instance from a plaintext key string.
    raw_key = key.encode("utf-8")
    if len(raw_key) == 44:
        return Fernet(raw_key)
    return Fernet(_base64_key(key))


def encrypt_nid(fernet: Fernet, value: str) -> bytes:
    # Encrypt a national ID value for storage in the database.
    return fernet.encrypt(value.encode("utf-8"))


def decrypt_nid(fernet: Fernet, value: bytes) -> str:
    # Decrypt a stored national ID back to plaintext.
    return fernet.decrypt(value).decode("utf-8")


def hash_bytes(content: bytes) -> str:
    # Hash file bytes for duplicate upload detection.
    return calculate_file_hash(content)
