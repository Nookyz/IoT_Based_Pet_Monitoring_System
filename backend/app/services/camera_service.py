from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.models.camera import Camera

# Compared against when the camera does not exist, so timing does not reveal valid ids.
_DUMMY_HASH = security.hash_token("dummy")


class CameraExistsError(Exception):
    pass


def create_camera(db: Session, camera_id: str, name: str) -> tuple[Camera, str]:
    """Register a camera. Returns the camera and its plain token (not stored)."""
    token = security.generate_token()
    camera = Camera(id=camera_id, name=name, token_hash=security.hash_token(token))
    db.add(camera)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise CameraExistsError(camera_id) from exc
    db.refresh(camera)
    return camera, token


def list_cameras(db: Session) -> list[Camera]:
    return list(db.scalars(select(Camera).order_by(Camera.created_at, Camera.id)))


def get_camera(db: Session, camera_id: str) -> Camera | None:
    return db.get(Camera, camera_id)


def delete_camera(db: Session, camera_id: str) -> bool:
    camera = db.get(Camera, camera_id)
    if camera is None:
        return False
    db.delete(camera)
    db.commit()
    return True


def verify_device_token(db: Session, camera_id: str, token: str) -> bool:
    camera = db.get(Camera, camera_id)
    expected = camera.token_hash if camera is not None else _DUMMY_HASH
    matches = security.verify_token(token, expected)
    return camera is not None and matches
