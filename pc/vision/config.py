"""Settings read from the environment. Command-line flags override these.

Only vision settings live here. The robot's host/port (ROBOT_HOST/ROBOT_PORT)
are deliberately NOT read: vision is independent of the drive.
"""
from __future__ import annotations

import math
import os
from typing import Mapping, Optional
from urllib.parse import urlsplit, urlunsplit

ENV_CAMERA_URL = "VISION_CAMERA_URL"
ENV_STALE_AFTER = "VISION_STALE_AFTER_S"
DEFAULT_STALE_AFTER_S = 1.0


def camera_url_from_env(env: Optional[Mapping[str, str]] = None) -> Optional[str]:
    env = os.environ if env is None else env
    return env.get(ENV_CAMERA_URL) or None


def stale_after_from_env(env: Optional[Mapping[str, str]] = None) -> float:
    env = os.environ if env is None else env
    raw = env.get(ENV_STALE_AFTER)
    if not raw:
        return DEFAULT_STALE_AFTER_S
    try:
        value = float(raw)
    except ValueError:
        raise ValueError(f"{ENV_STALE_AFTER} must be a number, got {raw!r}") from None
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{ENV_STALE_AFTER} must be > 0, got {value}")
    return value


def redact_url(url: str) -> str:
    """Hide credentials and query strings (tokens) before a URL is printed."""
    parts = urlsplit(url)
    netloc = parts.netloc
    if "@" in netloc:
        netloc = "***@" + netloc.rsplit("@", 1)[1]
    query = "***" if parts.query else ""
    return urlunsplit((parts.scheme, netloc, parts.path, query, ""))
