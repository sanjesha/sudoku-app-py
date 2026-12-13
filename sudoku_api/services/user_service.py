"""Maps an authenticated Auth0 identity onto a row in the users table."""

from collections.abc import Mapping
from typing import Any

from sqlalchemy.orm import Session

from sudoku_api.db.models import User
from sudoku_api.db.repositories import UserRepository

# Auth0 access tokens carry the name under a namespaced custom claim.
NAMESPACED_NAME_CLAIM = "https://api.sudoku-app.com/name"


class UserService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._users = UserRepository(session)

    def get_or_create_from_claims(self, claims: Mapping[str, Any]) -> User:
        """Returns the user the token belongs to, creating them on first sight."""
        auth0_id = claims["sub"]
        user = self._users.get_or_create(auth0_id, display_name_from_claims(claims))
        self._session.commit()
        return user


def display_name_from_claims(claims: Mapping[str, Any]) -> str:
    """The first non-blank of: `name`, the namespaced name claim, `sub`."""
    for claim in ("name", NAMESPACED_NAME_CLAIM):
        value = claims.get(claim)
        if isinstance(value, str) and value.strip():
            return value
    return claims["sub"]
