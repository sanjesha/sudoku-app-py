import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from sudoku_api.security.tokens import InvalidTokenError, TokenVerifier
from sudoku_api.services.user_service import NAMESPACED_NAME_CLAIM, display_name_from_claims

ISSUER = "https://issuer.test/"
AUDIENCE = "https://api.test"

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)

verifier = TokenVerifier(ISSUER, AUDIENCE, resolve_key=lambda _: KEY.public_key())


def make_token(key=KEY, **overrides) -> str:
    now = int(time.time())
    claims = {"sub": "auth0|abc", "iss": ISSUER, "aud": AUDIENCE, "iat": now, "exp": now + 300}
    claims.update(overrides)
    claims = {k: v for k, v in claims.items() if v is not None}
    return jwt.encode(claims, key, algorithm="RS256")


def test_accepts_a_valid_token():
    assert verifier.verify(make_token())["sub"] == "auth0|abc"


def test_accepts_audience_lists_containing_ours():
    assert verifier.verify(make_token(aud=["other", AUDIENCE]))


@pytest.mark.parametrize(
    "overrides",
    [
        {"aud": "https://someone-else"},
        {"iss": "https://evil.test/"},
        {"exp": int(time.time()) - 120},  # past the 60s clock-skew allowance
        {"sub": None},
        {"key": OTHER_KEY},
    ],
    ids=["wrong-audience", "wrong-issuer", "expired", "no-subject", "wrong-signature"],
)
def test_rejects_bad_tokens(overrides):
    with pytest.raises(InvalidTokenError):
        verifier.verify(make_token(**overrides))


def test_rejects_unsigned_tokens():
    token = jwt.encode({"sub": "x", "iss": ISSUER, "aud": AUDIENCE, "exp": 9999999999}, None, algorithm="none")
    with pytest.raises(InvalidTokenError):
        verifier.verify(token)


def test_rejects_garbage():
    with pytest.raises(InvalidTokenError):
        verifier.verify("not-a-jwt")


@pytest.mark.parametrize(
    ("claims", "expected"),
    [
        ({"sub": "auth0|1", "name": "Ada"}, "Ada"),
        ({"sub": "auth0|1", "name": "  ", NAMESPACED_NAME_CLAIM: "Grace"}, "Grace"),
        ({"sub": "auth0|1"}, "auth0|1"),
    ],
)
def test_display_name_fallbacks(claims, expected):
    assert display_name_from_claims(claims) == expected
