"""
Authentication & Token Utilities for SmartCivic AI.
Supports one configured Admin account and multiple Citizen accounts stored in SQLite.
Uses Python standard library PBKDF2-SHA256 password hashing and HMAC-SHA256 signed tokens.
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any, Dict, Optional


TOKEN_TTL_SECONDS = 7 * 24 * 3600  # 7 days
PBKDF2_ITERATIONS = 120_000


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def get_auth_secret(root_dir: str) -> bytes:
    """Returns AUTH_SECRET from environment or persists a local signing key."""
    env_secret = os.environ.get("AUTH_SECRET", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")

    secret_path = os.path.join(root_dir, "data", ".auth_secret")
    os.makedirs(os.path.dirname(secret_path), exist_ok=True)
    if os.path.exists(secret_path):
        with open(secret_path, "r", encoding="utf-8") as f:
            cached = f.read().strip()
            if cached:
                return cached.encode("utf-8")

    generated = secrets.token_urlsafe(48)
    with open(secret_path, "w", encoding="utf-8") as f:
        f.write(generated)
    return generated.encode("utf-8")


def hash_password(password: str) -> str:
    """Hashes a plaintext password with a random salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifies a plaintext password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        scheme, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def _read_dotenv_values() -> Dict[str, str]:
    """Reads key-value pairs from the project root .env file if present."""
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    env_path = os.path.join(root_dir, ".env")
    values: Dict[str, str] = {}
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    values[k.strip()] = v.strip().strip("'\"")
    return values


def get_admin_config() -> Dict[str, str]:
    """Reads the single administrator account configuration from .env / environment variables."""
    dotenv = _read_dotenv_values()
    username = dotenv.get("ADMIN_USERNAME") or os.environ.get("ADMIN_USERNAME", "admin")
    password = dotenv.get("ADMIN_PASSWORD") or os.environ.get("ADMIN_PASSWORD", "smartcivic_admin")
    name = dotenv.get("ADMIN_DISPLAY_NAME") or os.environ.get("ADMIN_DISPLAY_NAME", "Municipal Administrator")
    return {
        "username": username.strip() or "admin",
        "password": password,
        "name": name.strip() or "Municipal Administrator",
    }


def authenticate_admin(identifier: str, password: str) -> Optional[Dict[str, Any]]:
    """Validates credentials against the single configured administrator account."""
    cfg = get_admin_config()
    clean_id = identifier.strip().lower()
    if not clean_id:
        return None
    if hmac.compare_digest(clean_id, cfg["username"].lower()) and hmac.compare_digest(password, cfg["password"]):
        return {
            "id": "admin",
            "name": cfg["name"],
            "email": cfg["username"],
            "role": "admin",
            "ward": "All Wards",
        }
    return None


def create_access_token(user: Dict[str, Any], secret: bytes, ttl_seconds: int = TOKEN_TTL_SECONDS) -> str:
    """Creates a signed HMAC-SHA256 bearer token for the authenticated user."""
    payload = {
        "user_id": user["id"],
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "ward": user.get("ward", ""),
        "exp": int(time.time()) + ttl_seconds,
    }
    body = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(secret, body.encode("ascii"), hashlib.sha256).digest()
    return f"{body}.{_b64url_encode(sig)}"


def verify_access_token(token: str, secret: bytes) -> Optional[Dict[str, Any]]:
    """Verifies signature and expiration of a bearer token and returns user claims."""
    try:
        body, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(secret, body.encode("ascii"), hashlib.sha256).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        payload = json.loads(_b64url_decode(body).decode("utf-8"))
        if payload.get("exp", 0) < int(time.time()):
            return None
        return payload
    except Exception:
        return None
