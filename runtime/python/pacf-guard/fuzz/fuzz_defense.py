"""Atheris/libFuzzer target for PACF's untrusted request boundary."""

from __future__ import annotations

import sys
from pathlib import Path

import atheris

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

with atheris.instrument_imports():
    from pacf_guard.defense import DefenseAction, DefenseContext, DefenseEngine


def TestOneInput(data: bytes) -> None:
    if len(data) > 8192:
        return
    raw = bytes(data)
    text = raw.decode("utf-8", errors="replace")[:241]
    word = int.from_bytes(raw[:4].ljust(4, b"\x00"), "little")
    max_size = (int.from_bytes(raw[4:8].ljust(4, b"\x00"), "little") % 16384) + 1
    payload_size = int.from_bytes(raw[8:12].ljust(4, b"\x00"), "little") % 32769
    flags = raw[12:17].ljust(5, b"\x00")
    anomaly_score = (word % 1001) / 1000.0
    component = raw[17:177].decode("utf-8", errors="replace") or None

    try:
        context = DefenseContext(
            request_id=text or "fuzz-request",
            payload_size=payload_size,
            max_payload_size=max_size,
            schema_valid=bool(flags[0] & 1),
            authenticated=bool(flags[1] & 1),
            authorized=bool(flags[2] & 1),
            integrity_valid=bool(flags[3] & 1),
            rate_within_limit=bool(flags[4] & 1),
            anomaly_score=anomaly_score,
            repeated_policy_violations=word % 8,
            local_component_id=component,
        )
    except (TypeError, ValueError):
        return

    result = DefenseEngine().evaluate(context)
    if not isinstance(result.action, DefenseAction):
        raise AssertionError("defense engine returned an unknown action")


def main() -> None:
    atheris.Setup(sys.argv, TestOneInput)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
