"""Java & Kotlin static analyzer: package imports, empty catches, test shield."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Set

from forma.model import FileMetrics

from .base import (
    RepoContext,
    count_todos,
    detect_arch_guard,
    estimate_func_lengths,
    has_test_dir_segment,
    is_debris_path,
    module_dir_of,
    safe_read_text,
)

PACKAGE_RE = re.compile(r"^\s*package\s+([A-Za-z0-9_.]+)", re.M)
IMPORT_RE = re.compile(r"^\s*import\s+(?:static\s+)?([A-Za-z0-9_.]+)", re.M)
FUNC_RE = re.compile(r"^\s*(?:public|private|protected|internal|override|suspend|static)?\s*(?:fun\s+|[A-Za-z0-9_<>\[\]]+\s+[a-z][A-Za-z0-9_]*\s*\()")
EMPTY_CATCH_RE = re.compile(r"catch\s*\([^)]*\)\s*\{\s*\}")
SUPPRESS_RE = re.compile(r"@Suppress(?:Warnings)?\b")
TEST_ATTR_RE = re.compile(r"@Test\b")


class JvmAnalyzer:
    name = "java"
    extensions = (".java", ".kt", ".kts")

    def prepare(self, ctx: RepoContext) -> None:
        self._pkg_to_dir: Dict[str, str] = {}
        for rel in sorted(ctx.all_files):
            if rel.endswith(self.extensions):
                text = safe_read_text(ctx.root / rel)[:1024]
                m = PACKAGE_RE.search(text)
                if m:
                    self._pkg_to_dir[m.group(1)] = module_dir_of(rel)

    def analyze_file(self, rel_path: str, abs_path: Path, ctx: RepoContext) -> FileMetrics:
        text = safe_read_text(abs_path)
        lines = text.splitlines()
        loc = len(lines)
        fname = abs_path.name
        is_test = (
            fname.endswith(("Test.java", "Tests.java", "Test.kt", "Tests.kt"))
            or has_test_dir_segment(rel_path)
        )
        debris = is_debris_path(rel_path)
        mod_id = module_dir_of(rel_path)

        imports: Set[str] = set()
        for imp in IMPORT_RE.findall(text):
            parts = imp.split(".")
            for cut in range(len(parts), 1, -1):
                pkg = ".".join(parts[:cut])
                if pkg in self._pkg_to_dir and self._pkg_to_dir[pkg] != mod_id:
                    imports.add(self._pkg_to_dir[pkg])
                    break

        func_count, max_func_loc, long_funcs = estimate_func_lengths(lines, FUNC_RE)
        lang = "kotlin" if abs_path.suffix in {".kt", ".kts"} else "java"

        return FileMetrics(
            rel_path=rel_path,
            module_id=mod_id,
            language=lang,
            loc=loc,
            is_test=is_test,
            is_debris=debris,
            imports=sorted(imports),
            func_count=func_count,
            max_func_loc=max_func_loc,
            long_funcs=long_funcs,
            silent_errors=len(EMPTY_CATCH_RE.findall(text)) * 3 if not is_test else 0,
            escape_hatches=len(SUPPRESS_RE.findall(text)) * 2 if not is_test else 0,
            panic_calls=0,
            todos=count_todos(text),
            test_funcs=len(TEST_ATTR_RE.findall(text)) if is_test else 0,
            has_arch_guard=detect_arch_guard(rel_path, text, is_test),
        )
