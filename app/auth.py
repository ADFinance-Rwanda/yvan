# Authorization helpers for API key access and role-based control.

from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_api_key_info

security = HTTPBearer(auto_error=False)


class AuthInfo:
    def __init__(self, token: str, role: str, mfi_id: str, name: str):
        self.token = token
        self.role = role
        self.mfi_id = mfi_id
        self.name = name


def get_current_auth(credentials: HTTPAuthorizationCredentials = Security(security)) -> AuthInfo:
    # Validate the Bearer token and return auth metadata.
    if credentials is None or not credentials.scheme.lower() == "bearer":
        raise HTTPException(status_code=401, detail="Authorization header required")

    api_key = credentials.credentials
    info = get_api_key_info(api_key)
    if info is None:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return AuthInfo(token=info.token, role=info.role, mfi_id=info.mfi_id, name=info.name)


def authorize_mfi(accessing_mfi_id: str, auth: AuthInfo) -> None:
    # Ensure MFI users only access their own institution's data.
    if auth.role == "mfi_user" and auth.mfi_id != accessing_mfi_id:
        raise HTTPException(status_code=403, detail="Access denied for this MFI")


def authorize_admin(auth: AuthInfo) -> None:
    # Require account manager access for admin-only operations.
    if auth.role != "account_manager":
        raise HTTPException(status_code=403, detail="Admin access required")


def authorize_readonly(auth: AuthInfo) -> None:
    # Allow only users with read permissions to fetch reports or records.
    if auth.role not in {"account_manager", "support_engineer", "mfi_user"}:
        raise HTTPException(status_code=403, detail="Read access denied")
