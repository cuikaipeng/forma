"""Layer 1 base protocol and shared helpers for language analyzers."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Protocol, Set, Tuple

from forma.model import FileMetrics

DEFAULT_SKIP_DIRS: Set[str] = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "dist",
    "build",
    "target",
    "out",
    "bin",
    "obj",
    "vendor",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".next",
    ".nuxt",
    ".turbo",
    ".cache",
    ".idea",
    ".vscode",
    ".mygo",
    ".forma",
    "coverage",
    "Frameworks",
    "Assets.xcassets",
    "Pods",
    "DerivedData",
    "docs",
    "deploy",
    "resources",
    "assets",
    "public",
    "static",
    "migrations",
    "generated",
    "benchmarks",
    "__benchmarks__",
}

DEBRIS_SEGMENTS: Set[str] = {
    "poc",
    "pocs",
    "playground",
    "scratch",
    "tmp",
    "temp",
    "legacy",
    "deprecated",
    "old",
    "archive",
    "archived",
    "experimental",
    "prototypes",
    "prototype",
    "sandbox",
    "examples",
    "example",
    "samples",
    "sample",
}

TEST_DIR_SEGMENTS: Set[str] = {
    "test",
    "tests",
    "__tests__",
    "spec",
    "specs",
    "e2e",
    "integration",
    "dts-test",
    "dts-built-test",
    "type-tests",
    "__mocks__",
}

TODO_RE = re.compile(r"(?://|#|\*)\s*\b(?:TODO|FIXME|HACK|XXX)\b", re.IGNORECASE)
ARCH_GUARD_HINT_RE = re.compile(
    r"(?:architecture\s+violation|forbidden\s+(?:package|import)|layer\s+violation|deps_test|test_architecture|arch_test|import-linter)",
    re.IGNORECASE,
)


@dataclass
class RepoContext:
    """Pre-scanned repository metadata shared across all language analyzers."""

    root: Path
    all_files: Set[str] = field(default_factory=set)
    all_dirs: Set[str] = field(default_factory=set)
    go_module_path: str = ""
    go_module_root: str = ""
    py_roots: List[str] = field(default_factory=list)
    ts_aliases: Dict[str, str] = field(default_factory=dict)
    ts_base_url: str = ""
    ts_workspaces: Dict[str, str] = field(default_factory=dict)
    ts_workspace_dirs: List[str] = field(default_factory=list)
    rust_crates: Dict[str, str] = field(default_factory=dict)
    jvm_roots: List[str] = field(default_factory=list)


class LanguageAnalyzer(Protocol):
    """Pluggable contract implemented by each language scanner."""

    name: str
    extensions: Tuple[str, ...]

    def prepare(self, ctx: RepoContext) -> None:
        """Inspect repository manifests (go.mod, tsconfig, Cargo.toml, etc.)."""

    def analyze_file(self, rel_path: str, abs_path: Path, ctx: RepoContext) -> FileMetrics:
        """Parse one source file into deterministic FileMetrics."""


def safe_read_text(path: Path) -> str:
    """Read source text safely without failing on odd encodings."""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def is_debris_path(rel_path: str) -> bool:
    """Return True if path lives under an experimental/legacy/poc directory."""
    parts = [p.lower() for p in Path(rel_path).parts[:-1]]
    return any(part in DEBRIS_SEGMENTS for part in parts)


def has_test_dir_segment(rel_path: str) -> bool:
    """Return True if any directory component indicates a test folder."""
    parts = [p.lower() for p in Path(rel_path).parts[:-1]]
    return any(part in TEST_DIR_SEGMENTS for part in parts)


def module_dir_of(rel_path: str) -> str:
    """Normalize parent directory as module_id ('.' for root-level files)."""
    parent = os.path.dirname(rel_path)
    return parent if parent else "."


def count_todos(text: str) -> int:
    return len(TODO_RE.findall(text))


def detect_arch_guard(rel_path: str, text: str, is_test: bool) -> bool:
    if not is_test:
        return False
    lower = rel_path.lower()
    if any(k in lower for k in ("deps_test", "arch_test", "architecture_test", "test_arch", "test_deps")):
        return True
    return bool(ARCH_GUARD_HINT_RE.search(text))


def estimate_func_lengths(lines: List[str], pattern: re.Pattern) -> Tuple[int, int, int]:
    """Estimate (func_count, max_func_loc, long_funcs > 120 LOC) from start lines."""
    starts = [i for i, line in enumerate(lines) if pattern.match(line)]
    if not starts:
        return 0, 0, 0
    loc = len(lines)
    max_len = 0
    long_cnt = 0
    for idx, st in enumerate(starts):
        end = starts[idx + 1] if idx + 1 < len(starts) else loc
        flen = max(1, end - st)
        if flen > max_len:
            max_len = flen
        if flen > 120:
            long_cnt += 1
    return len(starts), max_len, long_cnt


def should_skip_dir(dirname: str) -> bool:
    if dirname in DEFAULT_SKIP_DIRS:
        return True
    if dirname.startswith(".") and dirname not in {".agents"}:
        return True
    return dirname.endswith((".xcodeproj", ".xcworkspace", ".egg-info", ".xcframework"))


def walk_repo_files(root: Path, extra_ignore: Optional[Iterable[str]] = None) -> Tuple[List[Tuple[str, Path]], Set[str]]:
    """Walk repository source files while skipping build artifacts and vendor dirs."""
    extra = set(extra_ignore or ())
    files: List[Tuple[str, Path]] = []
    dirs: Set[str] = {"."}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if not should_skip_dir(d) and d not in extra
        )
        rel_dir = Path(dirpath).relative_to(root).as_posix()
        dirs.add(rel_dir)
        for fname in sorted(filenames):
            if fname.startswith("."):
                continue
            full = Path(dirpath) / fname
            if full.is_symlink():
                continue
            rel = full.relative_to(root).as_posix()
            files.append((rel, full))
    return files, dirs
