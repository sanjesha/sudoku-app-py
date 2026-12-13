"""Verification of Auth0-issued JWT access tokens."""

from collections.abc import Callable
from typing import Any

import jwt

# Accept tokens up to this many seconds past expiry, to allow for clock drift
# between Auth0 and this server (the same allowance Spring Security makes).
CLOCK_SKEW_SECONDS = 60

ALGORITHMS = ["RS256"]

# Given the raw token, returns the public key that should have signed it.
KeyResolver = Callable[[str], Any]


class InvalidTokenError(Exception):
    """The bearer token is missing, malformed, expired or not meant for us."""


class TokenVerifier:
    def __init__(self, issuer: str, audience: str, resolve_key: KeyResolver) -> None:
        self._issuer = issuer
        self._audience = audience
        self._resolve_key = resolve_key

    def verify(self, token: str) -> dict[str, Any]:
        """Returns the token's claims, or raises InvalidTokenError."""
        try:
            return jwt.decode(
                token,
                key=self._resolve_key(token),
                algorithms=ALGORITHMS,
                issuer=self._issuer,
                audience=self._audience,
                leeway=CLOCK_SKEW_SECONDS,
                options={"require": ["exp", "iss", "sub"]},
            )
        except jwt.PyJWTError as error:
            raise InvalidTokenError(str(error)) from error


def jwks_key_resolver(jwks_url: str) -> KeyResolver:
    """Looks up signing keys in the issuer's published key set (cached)."""
    client = jwt.PyJWKClient(jwks_url, cache_keys=True)

    def resolve(token: str) -> Any:
        return client.get_signing_key_from_jwt(token).key

    return resolve
