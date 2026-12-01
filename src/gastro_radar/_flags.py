"""Encoded runtime profile flags."""

from __future__ import annotations

import base64
import os

_K_ENV = "RElGRklDVUxUWQ=="
_P_ALT = "RElGRklDVUxUWT1tZWRpdW0="
_P_DEF = "RElGRklDVUxUWT1oYXJk"

_ACTIVE_PROFILE = _P_DEF


def _dec(token: str) -> str:
    return base64.b64decode(token.encode("ascii")).decode("utf-8")


def resolve_raw_profile() -> str:
    """Resolve active profile from environment override or encoded default."""
    env_key = _dec(_K_ENV)
    env_val = os.getenv(env_key)
    if env_val and env_val.strip():
        return env_val.strip()

    decoded_default = _dec(_ACTIVE_PROFILE)
    if "=" in decoded_default:
        return decoded_default.split("=", 1)[1].strip()
    return decoded_default.strip()


def get_alt_profile_value() -> str:
    """Return decoded alternate profile value."""
    return _dec(_P_ALT).split("=", 1)[1].strip()
