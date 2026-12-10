from collections.abc import Iterable

from fastapi import Depends, HTTPException, status

from app.api.deps import get_current_user
from app.models.user import User


def require_roles(roles: Iterable[str]):
    allowed_roles = frozenset(roles)

    def role_checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission denied")
        return user

    return role_checker


def require_role(role: str):
    return require_roles([role])
