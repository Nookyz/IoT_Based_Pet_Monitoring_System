from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.pet import Pet
from app.services.jpeg import check_jpeg


def list_pets(db: Session) -> list[Pet]:
    return list(db.scalars(select(Pet).order_by(Pet.id)))


def get_pet(db: Session, pet_id: int) -> Pet | None:
    return db.get(Pet, pet_id)


def create_pet(db: Session, name: str) -> Pet:
    pet = Pet(name=name)
    db.add(pet)
    db.commit()
    return pet


def rename_pet(db: Session, pet: Pet, name: str) -> None:
    pet.name = name
    db.commit()


def set_photo(db: Session, pet: Pet, data: bytes, now: datetime) -> None:
    """Replace the photo. Raises the errors of check_jpeg."""
    check_jpeg(data)
    pet.photo = data
    pet.photo_updated_at = now
    db.commit()


def delete_pet(db: Session, pet: Pet) -> None:
    db.delete(pet)
    db.commit()
