# Application configuration values, API key parsing, and validation profiles.
import base64
import os
from dataclasses import dataclass
from typing import Dict, List

from dotenv import load_dotenv

load_dotenv()

# Application configuration and API key management.

DEFAULT_ENCRYPTION_KEY = base64.urlsafe_b64encode(b"adfinance-default-encryption-key-32")
DEFAULT_API_KEYS = [
    "mfi_token:mfi_user:mfi_1",
    "manager_token:account_manager:*",
    "support_token:support_engineer:*",
]

REQUIRED_SYSTEM_FIELDS = [
    "client_id",
    "client_name",
    "national_id",
    "loan_account",
    "loan_type",
    "disbursed_amount",
    "repayment_amount",
    "due_date",
    "status",
    "branch",
    "loan_officer",
]

SUPPORTED_EXTENSIONS = {"csv", "json"}
MAX_UPLOAD_SIZE_BYTES = int(os.environ.get("MAX_UPLOAD_SIZE", 10 * 1024 * 1024))


@dataclass
class APIKeyInfo:
    token: str
    role: str
    mfi_id: str
    name: str


def _parse_api_keys(raw: str) -> List[APIKeyInfo]:
    items: List[APIKeyInfo] = []
    for part in raw.split(","):
        value = part.strip()
        if not value:
            continue
        if ":" not in value:
            continue
        token, role, mfi_id = value.split(":", 2)
        items.append(APIKeyInfo(token=token, role=role, mfi_id=mfi_id, name=token))
    return items


# Load API keys and database settings from the environment.
API_KEYS: List[APIKeyInfo] = _parse_api_keys(os.environ.get("API_KEYS", ",".join(DEFAULT_API_KEYS)))
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./app.db")
ENCRYPTION_KEY = os.environ.get("ENCRYPTION_KEY")
if ENCRYPTION_KEY is None:
    ENCRYPTION_KEY = DEFAULT_ENCRYPTION_KEY.decode("utf-8")


def get_api_key_info(token: str) -> APIKeyInfo | None:
    # Resolve a bearer token into API key metadata.
    for item in API_KEYS:
        if item.token == token:
            return item
    return None


def get_allowed_profile() -> dict:
    # Return the default allowed values for record validation.
    return {
        "status": ["Active", "Defaulted", "Closed", "Pending"],
        "loan_type": ["Personal", "Group", "Mortgage", "SME"],
    }
