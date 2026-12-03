"""Resident-data descriptors and conservative data-movement estimation."""
from __future__ import annotations

from dataclasses import dataclass
import math

from .contracts import InputVersion


def _require_id(value: object, name: str) -> None:
    if not isinstance(value, str) or not value or len(value) > 160:
        raise ValueError(f"{name} must be a bounded non-empty string")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in value):
        raise ValueError(f"{name} cannot contain control characters")


@dataclass(frozen=True, slots=True)
class DataResidency:
    input_id: str
    version: str
    resource_id: str
    size_bytes: int

    def __post_init__(self) -> None:
        _require_id(self.input_id, "input_id")
        _require_id(self.version, "version")
        _require_id(self.resource_id, "resource_id")
        if type(self.size_bytes) is not int or self.size_bytes < 0:
            raise ValueError("size_bytes must be a non-negative integer")


@dataclass(frozen=True, slots=True)
class ResidentComputeCell:
    """A logical compute cell and the exact input versions currently resident there."""
    cell_id: str
    resource_id: str
    capacity_bytes: int
    resident_data: tuple[DataResidency, ...] = ()

    def __post_init__(self) -> None:
        _require_id(self.cell_id, "cell_id")
        _require_id(self.resource_id, "resource_id")
        if type(self.capacity_bytes) is not int or self.capacity_bytes < 0:
            raise ValueError("capacity_bytes must be a non-negative integer")
        if not isinstance(self.resident_data, tuple) or any(
            not isinstance(item, DataResidency) for item in self.resident_data
        ):
            raise TypeError("resident_data must be a tuple of DataResidency values")
        if any(item.resource_id != self.resource_id for item in self.resident_data):
            raise ValueError("resident data must belong to the cell's resource")
        keys = [(item.input_id, item.version) for item in self.resident_data]
        if len(keys) != len(set(keys)):
            raise ValueError("a cell cannot contain duplicate copies of the same input version")
        if sum(item.size_bytes for item in self.resident_data) > self.capacity_bytes:
            raise ValueError("resident data exceeds cell capacity")


@dataclass(frozen=True, slots=True)
class TransferLink:
    source_resource_id: str
    destination_resource_id: str
    bytes_per_second: float
    latency_seconds: float = 0.0

    def __post_init__(self) -> None:
        _require_id(self.source_resource_id, "source_resource_id")
        _require_id(self.destination_resource_id, "destination_resource_id")
        if self.source_resource_id == self.destination_resource_id:
            raise ValueError("transfer link endpoints must differ")
        if (type(self.bytes_per_second) not in (int, float)
                or not math.isfinite(self.bytes_per_second) or self.bytes_per_second <= 0):
            raise ValueError("bytes_per_second must be finite and positive")
        if (type(self.latency_seconds) not in (int, float)
                or not math.isfinite(self.latency_seconds) or self.latency_seconds < 0):
            raise ValueError("latency_seconds must be finite and non-negative")


@dataclass(frozen=True, slots=True)
class MovementEstimate:
    transfer_bytes: int
    transfer_seconds: float
    local_inputs: tuple[str, ...]
    moved_inputs: tuple[str, ...]
    source_resources: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.transfer_bytes) is not int or self.transfer_bytes < 0:
            raise ValueError("transfer_bytes must be a non-negative integer")
        if (type(self.transfer_seconds) not in (int, float)
                or not math.isfinite(self.transfer_seconds) or self.transfer_seconds < 0):
            raise ValueError("transfer_seconds must be finite and non-negative")
        for name in ("local_inputs", "moved_inputs", "source_resources"):
            value = getattr(self, name)
            if not isinstance(value, tuple) or any(not isinstance(item, str) or not item for item in value):
                raise TypeError(f"{name} must be a tuple of non-empty strings")


class UnknownDataResidencyError(RuntimeError):
    pass


class NoTransferRouteError(RuntimeError):
    pass


def estimate_data_movement(
    required_inputs: tuple[InputVersion, ...],
    target_resource_id: str,
    resident_cells: tuple[ResidentComputeCell, ...],
    transfer_links: tuple[TransferLink, ...],
) -> MovementEstimate:
    """Estimate only exact-version transfers; unknown data placement fails closed.

    The estimate is intentionally conservative: transfer latency is charged per
    moved input. A later transport layer may batch transfers after measuring it.
    """
    _require_id(target_resource_id, "target_resource_id")
    if not isinstance(required_inputs, tuple) or any(not isinstance(x, InputVersion) for x in required_inputs):
        raise TypeError("required_inputs must be a tuple of InputVersion values")
    if len({item.input_id for item in required_inputs}) != len(required_inputs):
        raise ValueError("required_inputs cannot contain duplicate input identities")
    if not isinstance(resident_cells, tuple) or any(not isinstance(x, ResidentComputeCell) for x in resident_cells):
        raise TypeError("resident_cells must be a tuple of ResidentComputeCell values")
    if not isinstance(transfer_links, tuple) or any(not isinstance(x, TransferLink) for x in transfer_links):
        raise TypeError("transfer_links must be a tuple of TransferLink values")
    if len({cell.cell_id for cell in resident_cells}) != len(resident_cells):
        raise ValueError("cell IDs must be unique")
    if len({(link.source_resource_id, link.destination_resource_id) for link in transfer_links}) != len(transfer_links):
        raise ValueError("transfer link pairs must be unique")

    copies: dict[tuple[str, str], list[DataResidency]] = {}
    for cell in resident_cells:
        for item in cell.resident_data:
            copies.setdefault((item.input_id, item.version), []).append(item)

    total_bytes = 0
    total_seconds = 0.0
    local: list[str] = []
    moved: list[str] = []
    sources: list[str] = []
    link_index = {(link.source_resource_id, link.destination_resource_id): link for link in transfer_links}

    for required in required_inputs:
        placements = copies.get((required.input_id, required.version), [])
        if not placements:
            raise UnknownDataResidencyError(
                f"no resident copy is known for input {required.input_id!r} version {required.version!r}"
            )
        if any(item.size_bytes != placements[0].size_bytes for item in placements):
            raise ValueError("replicas of the same input version disagree on size")
        if any(item.resource_id == target_resource_id for item in placements):
            local.append(required.input_id)
            continue

        candidates: list[tuple[float, str, int]] = []
        for item in placements:
            link = link_index.get((item.resource_id, target_resource_id))
            if link is None:
                continue
            seconds = link.latency_seconds + item.size_bytes / link.bytes_per_second
            candidates.append((seconds, item.resource_id, item.size_bytes))
        if not candidates:
            raise NoTransferRouteError(
                f"no transfer route to {target_resource_id!r} for input {required.input_id!r}"
            )
        seconds, source, size_bytes = min(candidates, key=lambda item: (item[0], item[1]))
        total_bytes += size_bytes
        total_seconds += seconds
        moved.append(required.input_id)
        sources.append(source)

    return MovementEstimate(
        transfer_bytes=total_bytes,
        transfer_seconds=total_seconds,
        local_inputs=tuple(sorted(local)),
        moved_inputs=tuple(sorted(moved)),
        source_resources=tuple(sorted(set(sources))),
    )
