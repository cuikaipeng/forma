"""Swift static analyzer with layer grouping and cross-module bridge detection."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Set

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

IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z0-9_]+)", re.M)
FUNC_RE = re.compile(r"^\s*(?:public|private|fileprivate|internal|open|override|static|class)?\s*func\s+")
TYPE_DECL_RE = re.compile(r"^\s*(?:public|private|internal|open|final)?\s*(?:class|struct|actor|extension)\s+([A-Za-z0-9_]+)", re.M)
TRY_OPT_RE = re.compile(r"\btry\?\s+")
TRY_FORCE_RE = re.compile(r"\btry!\s+")
FATAL_RE = re.compile(r"\bfatalError\s*\(")
EMPTY_CATCH_RE = re.compile(r"catch\s*\{\s*\}")
TEST_FUNC_RE = re.compile(r"^\s*func\s+test[A-Za-z0-9_]+\s*\(", re.M)


class SwiftAnalyzer:
    name = "swift"
    extensions = (".swift",)

    def prepare(self, ctx: RepoContext) -> None:
        self._target_dirs: Dict[str, str] = {}
        for d in sorted(ctx.all_dirs):
            parts = d.split("/")
            if "Sources" in parts:
                idx = parts.index("Sources")
                if idx + 1 < len(parts):
                    self._target_dirs[parts[idx + 1].lower()] = "/".join(parts[: idx + 2])

    def _module_for_swift(self, rel_path: str) -> str:
        parts = rel_path.split("/")
        # Group Sources/<Layer> (e.g. apps/ios/Sources/Features -> keep clean architectural unit)
        if "Sources" in parts:
            idx = parts.index("Sources")
            if idx + 2 < len(parts):
                return "/".join(parts[: idx + 2])
        return module_dir_of(rel_path)

    def analyze_file(self, rel_path: str, abs_path: Path, ctx: RepoContext) -> FileMetrics:
        text = safe_read_text(abs_path)
        lines = text.splitlines()
        loc = len(lines)
        fname = abs_path.name
        is_test = fname.endswith("Tests.swift") or fname.endswith("Test.swift") or has_test_dir_segment(rel_path)
        debris = is_debris_path(rel_path)
        mod_id = self._module_for_swift(rel_path)

        imports: Set[str] = set()
        for imp in IMPORT_RE.findall(text):
            low = imp.lower()
            if low in self._target_dirs and self._target_dirs[low] != mod_id:
                imports.add(self._target_dirs[low])
            # Cross-language bridge heuristic (e.g. Go mobile xcframework -> core/mobile)
            if low.endswith("core") and "core/mobile" in ctx.all_dirs:
                imports.add("core/mobile")

        # Within a single Swift app target, infer standard App -> Features -> Core edges
        if "/Sources/App" in rel_path:
            base = rel_path.split("/Sources/")[0] + "/Sources"
            for candidate in (f"{base}/Features", f"{base}/Core"):
                if candidate in ctx.all_dirs and candidate != mod_id:
                    imports.add(candidate)
        elif "/Sources/Features" in rel_path:
            base = rel_path.split("/Sources/")[0] + "/Sources"
            core_cand = f"{base}/Core"
            if core_cand in ctx.all_dirs and core_cand != mod_id:
                imports.add(core_cand)

        func_count, max_func_loc, long_funcs = estimate_func_lengths(lines, FUNC_RE)
        types = TYPE_DECL_RE.findall(text)
        type_methods: Dict[str, int] = {}
        if types and not is_test and func_count > 0:
            type_methods[types[0]] = func_count

        silent_errors = (
            len(TRY_OPT_RE.findall(text)) // 2 + len(EMPTY_CATCH_RE.findall(text)) * 3
            if not is_test
            else 0
        )
        escape_hatches = len(TRY_FORCE_RE.findall(text)) * 3 if not is_test else 0
        panic_calls = len(FATAL_RE.findall(text)) if not is_test else 0
        test_funcs = len(TEST_FUNC_RE.findall(text)) if is_test else 0

        return FileMetrics(
            rel_path=rel_path,
            module_id=mod_id,
            language=self.name,
            loc=loc,
            is_test=is_test,
            is_debris=debris,
            imports=sorted(imports),
            func_count=func_count,
            max_func_loc=max_func_loc,
            long_funcs=long_funcs,
            max_type_methods=max(type_methods.values()) if type_methods else 0,
            max_type_name=types[0] if type_methods else "",
            type_method_counts=type_methods,
            silent_errors=silent_errors,
            escape_hatches=escape_hatches,
            panic_calls=panic_calls,
            todos=count_todos(text),
            test_funcs=test_funcs,
            has_arch_guard=detect_arch_guard(rel_path, text, is_test),
        )
