"""Atheris/libFuzzer target for destination and URL boundary parsing."""

from __future__ import annotations

import sys
from pathlib import Path

import atheris

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

with atheris.instrument_imports():
    from pacf_guard.onion import TorProxyPolicy

POLICY = TorProxyPolicy(
    allowed_hosts=frozenset({"updates.example.org", "example.onion"})
)


def TestOneInput(data: bytes) -> None:
    if len(data) > 8192:
        return
    candidate = bytes(data).decode("utf-8", errors="replace")
    try:
        POLICY.validate_url(candidate)
    except (TypeError, ValueError, PermissionError):
        # Invalid and denied URLs are expected fuzz outcomes.
        return


def main() -> None:
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
