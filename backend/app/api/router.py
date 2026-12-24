from fastapi import APIRouter

from app.api.v1 import cameras, events, health, internal, pets

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(cameras.router)
api_router.include_router(events.router)
api_router.include_router(pets.router)
api_router.include_router(internal.router)
