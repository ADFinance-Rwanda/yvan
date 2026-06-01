# Routes for retrieving loan record changelog history.
from fastapi import APIRouter, Depends

from app.auth import AuthInfo, get_current_auth, authorize_readonly
from app.schemas import ChangelogEntryResponse, ChangelogResponse
from app.services.report import get_changelog
from app.database import get_db

router = APIRouter()


@router.get("/changelog/{loan_account}", response_model=ChangelogResponse)
def changelog(
    loan_account: str,
    auth: AuthInfo = Depends(get_current_auth),
    db=Depends(get_db),
) -> ChangelogResponse:
    authorize_readonly(auth)
    changes = get_changelog(db, loan_account)
    return ChangelogResponse(
        loan_account=loan_account,
        changes=[
            ChangelogEntryResponse(
                loan_account=change.loan_account,
                field_name=change.field_name,
                previous_value=change.previous_value,
                new_value=change.new_value,
                batch_id=change.batch_id,
                changed_at=change.changed_at,
                changed_by=change.changed_by,
            )
            for change in changes
        ],
    )
