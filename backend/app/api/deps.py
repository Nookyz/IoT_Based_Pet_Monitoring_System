from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.core import security
from app.core.config import Settings, get_settings

SettingsDep = Annotated[Settings, Depends(get_settings)]


def _bearer(authorization: str | None) -> str | None:
    if authorization is None:
        return None
    scheme, _, value = authorization.partition(" ")
    return value if scheme.lower() == "bearer" and value else None


def _require(token: str | None, expected: str) -> None:
    if token is None or not security.tokens_match(token, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_admin(
    settings: SettingsDep, authorization: Annotated[str | None, Header()] = None
) -> None:
    _require(_bearer(authorization), settings.admin_token)


def require_internal(
    settings: SettingsDep, authorization: Annotated[str | None, Header()] = None
) -> None:
    _require(_bearer(authorization), settings.internal_token)
