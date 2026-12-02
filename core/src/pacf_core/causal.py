"""Bounded causal dependency graph and conservative impact-radius calculation."""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class ImpactResult:
    changed_nodes: tuple[str, ...]
    affected_nodes: tuple[str, ...]
    requires_full_recompute: bool
    reason: str

class CausalDataFabric:
    """Track prerequisite-to-dependent edges; unknown history forces fallback."""
    def __init__(self, *, max_nodes: int = 100_000, max_edges: int = 500_000) -> None:
        if type(max_nodes) is not int or max_nodes < 1 or type(max_edges) is not int or max_edges < 1:
            raise ValueError("graph limits must be positive integers")
        self.max_nodes, self.max_edges = max_nodes, max_edges
        self._nodes: set[str] = set()
        self._outgoing: dict[str, set[str]] = {}
        self._edge_count = 0

    def add_node(self, node_id: str) -> None:
        self._validate_id(node_id)
        if node_id in self._nodes:
            return
        if len(self._nodes) >= self.max_nodes:
            raise OverflowError("causal node capacity reached")
        self._nodes.add(node_id)
        self._outgoing[node_id] = set()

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
        self._edge_count += 1

    def impact_radius(self, changed_nodes: tuple[str, ...]) -> ImpactResult:
        if not isinstance(changed_nodes, tuple) or not changed_nodes:
            raise ValueError("changed_nodes must be a non-empty tuple")
        if any(not isinstance(node, str) or not node for node in changed_nodes):
            raise ValueError("changed node IDs must be non-empty strings")
        if len(set(changed_nodes)) != len(changed_nodes):
            raise ValueError("changed_nodes cannot contain duplicates")
        if set(changed_nodes) - self._nodes:
            return ImpactResult(tuple(sorted(changed_nodes)), (), True, "unknown_dependency_history")
        visited = set(changed_nodes)
        queue = deque(changed_nodes)
        while queue:
            current = queue.popleft()
            for dependent in self._outgoing[current]:
                if dependent not in visited:
                    visited.add(dependent)
                    queue.append(dependent)
        return ImpactResult(tuple(sorted(changed_nodes)), tuple(sorted(visited - set(changed_nodes))),
                            False, "conservative_transitive_impact_computed")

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

    @staticmethod
    def _validate_id(node_id: str) -> None:
        if not isinstance(node_id, str) or not node_id or len(node_id) > 160:
            raise ValueError("node_id must be a non-empty string of at most 160 characters")
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in node_id):
            raise ValueError("node_id cannot contain control characters")
