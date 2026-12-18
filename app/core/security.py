from dataclasses import dataclass
from enum import Enum

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings

bearer_scheme = HTTPBearer(auto_error=False)


class Role(str, Enum):
    ADMIN = "admin"
    USER = "user"


@dataclass(frozen=True, slots=True)
class CurrentUser:
    subject: str
    roles: frozenset[Role]


def verify_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> CurrentUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token ausente",
        )
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
        ) from None

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
        )

    raw_roles = payload.get("roles", [])
    if isinstance(raw_roles, str):
        raw_roles = [raw_roles]
    roles: set[Role] = set()
    if isinstance(raw_roles, list):
        for item in raw_roles:
            try:
                roles.add(Role(item))
            except ValueError:
                continue

    return CurrentUser(subject=subject, roles=frozenset(roles))


def require_roles(*required: Role):
    """Exige que o usuário tenha ao menos um dos papéis informados."""
    required_set = frozenset(required)
    if not required_set:
        raise ValueError("require_roles precisa de ao menos um papel")

    def dependency(user: CurrentUser = Depends(verify_token)) -> CurrentUser:
        if user.roles.isdisjoint(required_set):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permissão insuficiente",
            )
        return user

    return dependency
