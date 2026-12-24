from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Path, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.pet import Pet
from app.schemas.pet import PetRead, PetWrite
from app.services import jpeg, pet_service

router = APIRouter(prefix="/pets", tags=["pets"], dependencies=[Depends(require_admin)])

DbDep = Annotated[Session, Depends(get_db)]


def _find_pet(pet_id: Annotated[int, Path(ge=1, le=2_147_483_647)], db: DbDep) -> Pet:
    pet = pet_service.get_pet(db, pet_id)
    if pet is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pet not found")
    return pet


PetDep = Annotated[Pet, Depends(_find_pet)]


@router.get("", response_model=list[PetRead])
def list_pets(db: DbDep) -> list[Pet]:
    return pet_service.list_pets(db)


@router.post("", status_code=status.HTTP_201_CREATED, response_model=PetRead)
def create_pet(body: PetWrite, db: DbDep) -> Pet:
    return pet_service.create_pet(db, body.name)


@router.patch("/{pet_id}", response_model=PetRead)
def rename_pet(pet: PetDep, body: PetWrite, db: DbDep) -> Pet:
    pet_service.rename_pet(db, pet, body.name)
    return pet


@router.delete("/{pet_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pet(pet: PetDep, db: DbDep) -> None:
    pet_service.delete_pet(db, pet)


@router.put("/{pet_id}/photo", response_model=PetRead)
def set_photo(pet: PetDep, photo: Annotated[UploadFile, File()], db: DbDep) -> Pet:
    """Replace the photo with a JPEG of up to 1 MiB."""
    try:
        # One byte more than the limit is enough to detect an oversized file.
        pet_service.set_photo(db, pet, photo.file.read(jpeg.MAX_JPEG_BYTES + 1), datetime.now(UTC))
    except jpeg.JpegTooLargeError:
        raise HTTPException(413, "Photo is larger than 1 MiB") from None
    except jpeg.NotJpegError:
        raise HTTPException(422, "Photo is not a JPEG") from None
    return pet


@router.get("/{pet_id}/photo")
def get_photo(pet: PetDep) -> Response:
    if pet.photo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Photo not found")
    # The address stays the same when the photo is replaced, so it must not be cached.
    return Response(pet.photo, media_type="image/jpeg", headers={"Cache-Control": "no-store"})
