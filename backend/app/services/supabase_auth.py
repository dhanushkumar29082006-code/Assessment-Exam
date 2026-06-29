import time
import requests
from jose import jwt
from jose.utils import base64url_decode
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend
from ..core.config import settings


_JWKS_CACHE = {"jwks": None, "fetched_at": 0}


def _fetch_jwks():
    now = time.time()
    if _JWKS_CACHE["jwks"] and now - _JWKS_CACHE["fetched_at"] < 3600:
        return _JWKS_CACHE["jwks"]
    url = settings.SUPABASE_URL.rstrip("/") + "/.well-known/jwks.json"
    r = requests.get(url, timeout=5)
    r.raise_for_status()
    jwks = r.json()
    _JWKS_CACHE["jwks"] = jwks
    _JWKS_CACHE["fetched_at"] = now
    return jwks


def _jwk_to_pem(jwk_dict: dict) -> bytes:
    # Convert RSA JWK to PEM
    n_b = base64url_decode(jwk_dict["n"].encode("utf-8"))
    e_b = base64url_decode(jwk_dict["e"].encode("utf-8"))
    n = int.from_bytes(n_b, "big")
    e = int.from_bytes(e_b, "big")
    public_numbers = rsa.RSAPublicNumbers(e, n)
    pubkey = public_numbers.public_key(default_backend())
    pem = pubkey.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return pem


def verify_token(token: str) -> dict:
    """Verify Supabase JWT using JWKS and return claims. Raises on failure."""
    jwks = _fetch_jwks()
    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    key = None
    for k in jwks.get("keys", []):
        if k.get("kid") == kid:
            key = k
            break
    if not key:
        raise Exception("JWK with kid not found")

    pem = _jwk_to_pem(key)
    # Note: Supabase tokens may not require audience verification here; adjust as needed.
    claims = jwt.decode(token, pem, algorithms=[key.get("alg", "RS256")], options={"verify_aud": False})
    return claims
