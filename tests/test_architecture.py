"""Automated architecture guardrails enforcing forma's own layer boundaries.

Ensures forma practices what it preaches:
  Layer 0: forma.model      (stdlib only, zero internal deps)
  Layer 1: forma.analyzers  (depends ONLY on forma.model)
  Layer 2: forma.themes     (depends ONLY on forma.model)
  Layer 2: forma.engine     (depends ONLY on forma.model & forma.analyzers)
  Layer 3: forma.cli        (thin adapter)
"""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from typing import Dict, Set

from forma.engine import find_cycles, scan_repository
from forma.model import DepEdge

REPO_ROOT = Path(__file__).resolve().parent.parent
PKG_ROOT = REPO_ROOT / "forma"
MAX_PY_FILE_LOC = 450

ALLOWED_DEPS: Dict[str, Set[str]] = {
    "model": set(),
    "analyzers": {"model"},
    "themes": {"model"},
    "engine": {"model", "analyzers"},
    "cli": {"model", "engine", "themes"},
}


def _layer_of(py_file: Path) -> str:
    rel = py_file.relative_to(PKG_ROOT)
    return rel.parts[0] if len(rel.parts) > 1 else ""


def _forma_imports(py_file: Path) -> Set[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    found: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("forma."):
                    found.add(alias.name.split(".")[1])
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.module.startswith("forma."):
                found.add(node.module.split(".")[1])
    return found


class TestArchitectureGuardrails(unittest.TestCase):
    def test_layer_dependency_boundaries(self) -> None:
        violations = []
        for py_file in sorted(PKG_ROOT.rglob("*.py")):
            layer = _layer_of(py_file)
            if layer not in ALLOWED_DEPS:
                continue
            allowed = ALLOWED_DEPS[layer] | {layer}
            for target_layer in _forma_imports(py_file):
                if target_layer not in allowed:
                    violations.append(
                        f"architecture violation: {py_file.relative_to(REPO_ROOT)} "
                        f"(layer={layer}) imports forbidden layer '{target_layer}'"
                    )
        self.assertEqual(violations, [], "\n".join(violations))

    def test_zero_circular_layer_dependencies(self) -> None:
        edges = []
        seen = set()
        for py_file in sorted(PKG_ROOT.rglob("*.py")):
            layer = _layer_of(py_file)
            if layer not in ALLOWED_DEPS:
                continue
            for target in _forma_imports(py_file):
                if target != layer and target in ALLOWED_DEPS and (layer, target) not in seen:
                    seen.add((layer, target))
                    edges.append(DepEdge(source=layer, target=target))
        cycles = find_cycles(list(ALLOWED_DEPS.keys()), edges)
        self.assertEqual(cycles, [], f"Circular layer dependencies detected: {cycles}")

        report = scan_repository(REPO_ROOT)
        self.assertEqual(report.cycles, [], f"Directory-level circular dependencies detected: {report.cycles}")

    def test_no_oversized_python_source_files(self) -> None:
        oversized = []
        for py_file in sorted(PKG_ROOT.rglob("*.py")):
            loc = len(py_file.read_text(encoding="utf-8").splitlines())
            if loc > MAX_PY_FILE_LOC:
                oversized.append(f"{py_file.relative_to(REPO_ROOT)}: {loc} LOC (limit {MAX_PY_FILE_LOC})")
        self.assertEqual(oversized, [], "\n".join(oversized))


if __name__ == "__main__":
    unittest.main()
