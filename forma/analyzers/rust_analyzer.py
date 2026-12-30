"""Rust static analyzer: Cargo workspace crates, crate::/super:: imports, smells."""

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

USE_CRATE_RE = re.compile(r"^\s*(?:pub\s+)?use\s+crate::([A-Za-z0-9_:]+)", re.M)
USE_EXT_RE = re.compile(r"^\s*(?:pub\s+)?use\s+([A-Za-z0-9_]+)::", re.M)
FUNC_RE = re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+")
UNWRAP_RE = re.compile(r"\.unwrap\s*\(\)")
UNSAFE_RE = re.compile(r"\bunsafe\s*\{")
PANIC_RE = re.compile(r"\b(?:panic!|todo!|unimplemented!)\s*\(")
TEST_ATTR_RE = re.compile(r"#\[(?:tokio::)?test\]")
PKG_NAME_RE = re.compile(r'^\s*name\s*=\s*"([^"]+)"', re.M)


class RustAnalyzer:
    name = "rust"
    extensions = (".rs",)

    def prepare(self, ctx: RepoContext) -> None:
        crates: Dict[str, str] = {}
        for rel in sorted(ctx.all_files):
            if rel.endswith("Cargo.toml"):
                text = safe_read_text(ctx.root / rel)
                if "[package]" not in text:
                    continue
                m = PKG_NAME_RE.search(text)
                if m:
                    crate_name = m.group(1).replace("-", "_")
                    parent = module_dir_of(rel)
                    src_dir = "src" if parent == "." else f"{parent}/src"
                    crates[crate_name] = src_dir if src_dir in ctx.all_dirs else parent
        ctx.rust_crates = crates

    def analyze_file(self, rel_path: str, abs_path: Path, ctx: RepoContext) -> FileMetrics:
        text = safe_read_text(abs_path)
        lines = text.splitlines()
        loc = len(lines)
        is_test = has_test_dir_segment(rel_path) or rel_path.endswith("_test.rs")
        debris = is_debris_path(rel_path)
        mod_id = module_dir_of(rel_path)

        # Find nearest src/ root for crate:: resolution
        parts = rel_path.split("/")
        src_root = "src"
        if "src" in parts:
            src_root = "/".join(parts[: parts.index("src") + 1])

        imports: Set[str] = set()
        for path_expr in USE_CRATE_RE.findall(text):
            first = path_expr.split("::")[0]
            cand_dir = f"{src_root}/{first}"
            if cand_dir in ctx.all_dirs and cand_dir != mod_id:
                imports.add(cand_dir)
            elif f"{cand_dir}.rs" in ctx.all_files and src_root != mod_id:
                imports.add(src_root)

        for crate_ref in USE_EXT_RE.findall(text):
            if crate_ref in ctx.rust_crates and ctx.rust_crates[crate_ref] != mod_id:
                imports.add(ctx.rust_crates[crate_ref])

        func_count, max_func_loc, long_funcs = estimate_func_lengths(lines, FUNC_RE)
        test_funcs = len(TEST_ATTR_RE.findall(text))
        # In Rust, inline #[cfg(test)] adds real test protection to the production module!
        has_inline_tests = test_funcs > 0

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
            silent_errors=0,
            escape_hatches=(
                len(UNWRAP_RE.findall(text)) // 2 + len(UNSAFE_RE.findall(text)) * 3
                if not is_test
                else 0
            ),
            panic_calls=len(PANIC_RE.findall(text)) if not is_test else 0,
            todos=count_todos(text),
            test_funcs=test_funcs if (is_test or has_inline_tests) else 0,
            has_arch_guard=detect_arch_guard(rel_path, text, is_test or has_inline_tests),
        )
