"""Bounded causal DAG, versioned change events, and recompute-frontier planning."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import heapq


@dataclass(frozen=True, slots=True)
class ImpactResult:
    changed_nodes: tuple[str, ...]
    affected_nodes: tuple[str, ...]
    requires_full_recompute: bool
    reason: str


@dataclass(frozen=True, slots=True)
class RecomputeFrontier:
    changed_nodes: tuple[str, ...]
    first_wave: tuple[str, ...]
    recompute_order: tuple[str, ...]
    requires_full_recompute: bool
    reason: str
    change_sequence: int | None = None


class CausalDataFabric:
    """Track prerequisite -> dependent edges; uncertainty always falls back broadly."""
    def __init__(self, *, max_nodes: int = 100_000, max_edges: int = 500_000) -> None:
        if type(max_nodes) is not int or max_nodes < 1 or type(max_edges) is not int or max_edges < 1:
            raise ValueError("graph limits must be positive integers")
        self.max_nodes = max_nodes
        self.max_edges = max_edges
        self._nodes: set[str] = set()
        self._outgoing: dict[str, set[str]] = {}
        self._incoming: dict[str, set[str]] = {}
        self._versions: dict[str, str | None] = {}
        self._edge_count = 0
        self._change_sequence = 0

    def add_node(self, node_id: str, *, version: str | None = None) -> None:
        self._validate_id(node_id)
        if version is not None:
            self._validate_id(version)
        if node_id in self._nodes:
            if version is not None and self._versions[node_id] not in (None, version):
                raise ValueError("an existing node version cannot be silently replaced")
            if version is not None:
                self._versions[node_id] = version
            return
        if len(self._nodes) >= self.max_nodes:
            raise OverflowError("causal node capacity reached")
        self._nodes.add(node_id)
        self._outgoing[node_id] = set()
        self._incoming[node_id] = set()
        self._versions[node_id] = version

    def add_dependency(self, prerequisite: str, dependent: str) -> None:
        if prerequisite not in self._nodes or dependent not in self._nodes:
            raise KeyError("both dependency nodes must be registered first")
        if prerequisite == dependent or self._reachable(dependent, prerequisite):
            raise ValueError("dependency would create a cycle")
        if dependent in self._outgoing[prerequisite]:
            return
        if self._edge_count >= self.max_edges:
            raise OverflowError("causal edge capacity reached")
        self._outgoing[prerequisite].add(dependent)
        self._incoming[dependent].add(prerequisite)
        self._edge_count += 1

    def impact_radius(self, changed_nodes: tuple[str, ...]) -> ImpactResult:
        changed = self._validate_changed_nodes(changed_nodes)
        if set(changed) - self._nodes:
            return ImpactResult(changed, (), True, "unknown_dependency_history")
        visited = set(changed)
        queue = deque(changed)
        while queue:
            current = queue.popleft()
            for dependent in self._outgoing[current]:
                if dependent not in visited:
                    visited.add(dependent)
                    queue.append(dependent)
        return ImpactResult(
            changed,
            tuple(sorted(visited - set(changed))),
            False,
            "conservative_transitive_impact_computed",
        )

    def recompute_frontier(
        self,
        changed_nodes: tuple[str, ...],
        *,
        change_sequence: int | None = None,
    ) -> RecomputeFrontier:
        """Return invalidated descendants in dependency-safe order and first ready wave."""
        changed = self._validate_changed_nodes(changed_nodes)
        impact = self.impact_radius(changed)
        if impact.requires_full_recompute:
            return RecomputeFrontier(changed, (), (), True, impact.reason, change_sequence)

        affected = set(impact.affected_nodes)
        indegree = {
            node: sum(1 for parent in self._incoming[node] if parent in affected)
            for node in affected
        }
        ready = [node for node, degree in indegree.items() if degree == 0]
        heapq.heapify(ready)
        first_wave = tuple(sorted(ready))
        order: list[str] = []
        while ready:
            current = heapq.heappop(ready)
            order.append(current)
            for child in self._outgoing[current] & affected:
                indegree[child] -= 1
                if indegree[child] == 0:
                    heapq.heappush(ready, child)
        if len(order) != len(affected):
            return RecomputeFrontier(changed, (), (), True, "dependency_order_incomplete", change_sequence)
        return RecomputeFrontier(
            changed,
            first_wave,
            tuple(order),
            False,
            "versioned_recompute_frontier_computed",
            change_sequence,
        )

    def record_change(
        self,
        node_id: str,
        *,
        expected_previous_version: str,
        new_version: str,
    ) -> RecomputeFrontier:
        """Apply a compare-and-swap version event; stale/unknown history forces fallback."""
        self._validate_id(node_id)
        self._validate_id(expected_previous_version)
        self._validate_id(new_version)
        if node_id not in self._nodes:
            return RecomputeFrontier((node_id,), (), (), True, "unknown_changed_node", None)
        current = self._versions[node_id]
        if current is None or current != expected_previous_version:
            return RecomputeFrontier((node_id,), (), (), True, "stale_or_unknown_version_history", None)
        if new_version == current:
            return RecomputeFrontier((node_id,), (), (), False, "version_unchanged", self._change_sequence)
        self._versions[node_id] = new_version
        self._change_sequence += 1
        return self.recompute_frontier((node_id,), change_sequence=self._change_sequence)

    def current_version(self, node_id: str) -> str | None:
        if node_id not in self._nodes:
            raise KeyError(node_id)
        return self._versions[node_id]

    def _reachable(self, start: str, target: str) -> bool:
        pending, seen = [start], set()
        while pending:
            node = pending.pop()
            if node == target:
                return True
            if node in seen:
                continue
            seen.add(node)
            pending.extend(self._outgoing[node] - seen)
        return False

    @classmethod
    def _validate_changed_nodes(cls, changed_nodes: tuple[str, ...]) -> tuple[str, ...]:
        if not isinstance(changed_nodes, tuple) or not changed_nodes:
            raise ValueError("changed_nodes must be a non-empty tuple")
        for node in changed_nodes:
            cls._validate_id(node)
        if len(set(changed_nodes)) != len(changed_nodes):
            raise ValueError("changed_nodes cannot contain duplicates")
        return tuple(sorted(changed_nodes))

    @staticmethod
    def _validate_id(node_id: str) -> None:
        if not isinstance(node_id, str) or not node_id or len(node_id) > 160:
            raise ValueError("node_id must be a non-empty string of at most 160 characters")
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in node_id):
            raise ValueError("node_id cannot contain control characters")
