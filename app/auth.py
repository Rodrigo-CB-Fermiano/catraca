"""Senhas com PBKDF2 e sessões assinadas por HMAC."""

import base64
import hashlib
import hmac
import json
import secrets
import time

from . import config

SESSION_DAYS = 7


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 120000
    ).hex()
    return salt + "$" + digest


def verify_password(password, stored):
    try:
        salt_hex, digest = stored.split("$", 1)
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 120000
        ).hex()
        return hmac.compare_digest(candidate, digest)
    except (ValueError, TypeError):
        return False


def encode_session(user):
    payload = {
        "id": user["id"],
        "name": user["name"],
        "role": user["role"],
        "exp": time.time() + SESSION_DAYS * 86400,
    }
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    encoded = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    signature = hmac.new(config.secret(), encoded.encode("ascii"), hashlib.sha256).hexdigest()
    return encoded + "." + signature


def decode_session(cookie):
    try:
        encoded, signature = cookie.split(".", 1)
        expected = hmac.new(config.secret(), encoded.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        padding = "=" * (-len(encoded) % 4)
        raw = base64.urlsafe_b64decode(encoded + padding)
        payload = json.loads(raw.decode("utf-8"))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except (ValueError, TypeError, KeyError):
        return None


def current_user(handler):
    cookie_header = handler.headers.get("Cookie", "")
    for part in cookie_header.split(";"):
        name, _, value = part.strip().partition("=")
        if name == "session":
            return decode_session(value)
    return None


def require(handler, *roles):
    """Devolve o usuário ou uma Response de redirecionamento/erro."""
    from .http import redirect, text

    user = current_user(handler)
    if user is None:
        return redirect("/login")
    if roles and user.get("role") not in roles:
        return text("<h1>403 — Acesso negado</h1>", status=403)
    return user
