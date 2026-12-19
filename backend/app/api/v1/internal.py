from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import require_internal
from app.db.session import get_db
from app.schemas.camera import DeviceAuthRequest, DeviceAuthResponse
from app.services import camera_service

# For services inside the Docker network only. Do not publish through Nginx.
router = APIRouter(
    prefix="/internal", tags=["internal"], dependencies=[Depends(require_internal)]
)


@router.post("/device-auth", response_model=DeviceAuthResponse)
def device_auth(
    body: DeviceAuthRequest, db: Annotated[Session, Depends(get_db)]
) -> DeviceAuthResponse:
    """Check a camera token for the ingest service. The token goes in the body to keep it out of URLs."""
    if not camera_service.verify_device_token(db, body.camera_id, body.token):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid camera credentials")
    return DeviceAuthResponse(camera_id=body.camera_id)
