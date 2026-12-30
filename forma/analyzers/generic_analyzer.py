"""Generic fallback analyzer for C/C++, C#, Ruby, PHP, Dart, and other languages."""

from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import Dict, Set

from forma.model import FileMetrics

from .base import (
    RepoContext,
    count_todos,
    detect_arch_guard,
    has_test_dir_segment,
    is_debris_path,
    module_dir_of,
    safe_read_text,
)

GENERIC_EXT_MAP: Dict[str, str] = {
    ".c": "c",
    ".h": "c",
    ".cc": "cpp",
    ".cpp": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".rb": "ruby",
    ".php": "php",
    ".dart": "dart",
    ".ex": "elixir",
    ".exs": "elixir",
    ".scala": "scala",
    ".lua": "lua",
    ".zig": "zig",
}

INCLUDE_RE = re.compile(r'^\s*#include\s+"([^"]+)"', re.M)


class GenericAnalyzer:
    name = "generic"
    extensions = tuple(GENERIC_EXT_MAP.keys())

    def prepare(self, ctx: RepoContext) -> None:
        return None

    def analyze_file(self, rel_path: str, abs_path: Path, ctx: RepoContext) -> FileMetrics:
        text = safe_read_text(abs_path)
        lines = text.splitlines()
        loc = len(lines)
        lower = rel_path.lower()
        is_test = (
            "test" in abs_path.stem.lower()
            or "spec" in abs_path.stem.lower()
            or has_test_dir_segment(rel_path)
        )
        debris = is_debris_path(rel_path)
        mod_id = module_dir_of(rel_path)
        lang = GENERIC_EXT_MAP.get(abs_path.suffix.lower(), "other")

        imports: Set[str] = set()
        if lang in {"c", "cpp"}:
            for inc in INCLUDE_RE.findall(text):
                cand = posixpath.normpath(f"{mod_id}/{inc}").lstrip("./")
                if cand in ctx.all_files:
                    target = module_dir_of(cand)
                    if target != mod_id:
                        imports.add(target)

        return FileMetrics(
            rel_path=rel_path,
            module_id=mod_id,
            language=lang,
            loc=loc,
            is_test=is_test,
            is_debris=debris,
            imports=sorted(imports),
            todos=count_todos(text),
            test_funcs=1 if is_test else 0,
            has_arch_guard=detect_arch_guard(rel_path, text, is_test),
        )
