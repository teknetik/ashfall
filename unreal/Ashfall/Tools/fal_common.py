"""Shared Fal.ai API client helpers for Ashfall asset generation tools."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path


class FalQuotaError(RuntimeError):
    """Raised when Fal returns 402/429 or an exhausted-credit message."""


def load_fal_key(repo_root: Path) -> str:
    env_key = os.environ.get("FAL_KEY", "").strip()
    if env_key:
        return env_key
    env_file = repo_root / ".env"
    if not env_file.exists():
        raise RuntimeError(".env file not found at repository root")
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == "FAL_KEY":
            val = v.strip().strip('"').strip("'")
            if val:
                return val
    raise RuntimeError("FAL_KEY not found in .env")


def http_json(method: str, url: str, headers: dict[str, str], body: dict | None = None, timeout: int = 60) -> dict:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
    except urllib.error.HTTPError as err:
        text = err.read().decode("utf-8", errors="replace")[:300]
        if err.code in (402, 429) or "credit" in text.lower() or "exhausted" in text.lower():
            raise FalQuotaError(f"FAL quota/credit error ({err.code}): {text}") from err
        raise RuntimeError(f"FAL HTTP {err.code} on {url}: {text}") from err


def download_bytes(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()
