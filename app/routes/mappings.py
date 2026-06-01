# Routes for managing field mappings between upload data and system fields.

from fastapi import APIRouter, Depends, HTTPException

from app.auth import AuthInfo, get_current_auth, authorize_mfi
from app.database import get_db
from app.schemas import FieldMappingResponse, MappingRequest
from app.services.ingest import get_batch
from app.services.mapping import create_or_update_mapping, get_saved_mapping
from app.services.process import process_batch
from app.utils import build_fernet
from app.config import ENCRYPTION_KEY

router = APIRouter()


@router.post("/mappings", response_model=FieldMappingResponse)
def save_mapping(
    request: MappingRequest,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> FieldMappingResponse:
    authorize_mfi(request.mfi_id, auth)
    mapping = create_or_update_mapping(db, request.mfi_id, request.mapping)
    if request.batch_id:
        batch = get_batch(db, request.batch_id)
        authorize_mfi(batch.mfi_id, auth)
        if batch.status == "pending_mapping":
            process_batch(db, batch, auth, build_fernet(ENCRYPTION_KEY))
    return FieldMappingResponse(mfi_id=mapping.mfi_id, mapping=mapping.mapping)


@router.get("/mappings/{mfi_id}", response_model=FieldMappingResponse)
def get_mapping(
    mfi_id: str,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> FieldMappingResponse:
    authorize_mfi(mfi_id, auth)
    mapping = get_saved_mapping(db, mfi_id)
    if mapping is None:
        raise HTTPException(status_code=404, detail="Field mapping not found")
    return FieldMappingResponse(mfi_id=mapping.mfi_id, mapping=mapping.mapping)
