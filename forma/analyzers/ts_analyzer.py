"""TypeScript / JavaScript static analyzer with tsconfig alias & relative import resolution."""

from __future__ import annotations

import json
import posixpath
import re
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

IMPORT_RE = re.compile(
    r"""(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]|require\(\s*['"]([^'"]+)['"]\s*\)|import\(\s*['"]([^'"]+)['"]\s*\)"""
)
FUNC_RE = re.compile(
    r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\s+\w+|(?:const|let)\s+\w+\s*=\s*(?:async\s*)?\([^)]*\)\s*=>)"
)
CLASS_RE = re.compile(r"^\s*(?:export\s+)?(?:abstract\s+)?class\s+(\w+)", re.M)
EMPTY_CATCH_RE = re.compile(r"catch\s*(?:\([^)]*\))?\s*\{\s*(?://[^\n]*)?\s*\}")
TS_ESCAPE_RE = re.compile(r"@ts-ignore|@ts-expect-error|@ts-nocheck|eslint-disable")
ANY_RE = re.compile(r"(?::\s*any\b|\bas\s+any\b|<any>)")
TEST_CALL_RE = re.compile(r"\b(?:it|test)\s*\(")
JSON_COMMENT_RE = re.compile(r"//.*?$|/\*.*?\*/", re.S | re.M)

TS_EXTS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")


class TypeScriptAnalyzer:
    name = "typescript"
    extensions = TS_EXTS

    def prepare(self, ctx: RepoContext) -> None:
        for cfg_name in ("tsconfig.json", "jsconfig.json"):
            cfg = ctx.root / cfg_name
            if not cfg.is_file():
                continue
            raw = JSON_COMMENT_RE.sub("", safe_read_text(cfg))
            raw = re.sub(r",\s*([}\]])", r"\1", raw)
            try:
                data = json.loads(raw)
            except ValueError:
                continue
            opts = data.get("compilerOptions", {})
            ctx.ts_base_url = str(opts.get("baseUrl", "")).strip("./")
            paths = opts.get("paths", {})
            if isinstance(paths, dict):
                for alias, targets in paths.items():
                    if isinstance(targets, list) and targets:
                        a_prefix = alias.rstrip("*")
                        t_prefix = str(targets[0]).rstrip("*").lstrip("./")
                        if ctx.ts_base_url and not t_prefix.startswith(ctx.ts_base_url):
                            t_prefix = posixpath.normpath(f"{ctx.ts_base_url}/{t_prefix}")
                        ctx.ts_aliases[a_prefix] = t_prefix
            break

    def _resolve_target(self, candidate: str, ctx: RepoContext) -> str:
        norm = posixpath.normpath(candidate).lstrip("./")
        if norm in ctx.all_dirs:
            return norm
        for ext in TS_EXTS:
            if f"{norm}{ext}" in ctx.all_files:
                return module_dir_of(f"{norm}{ext}")
            if f"{norm}/index{ext}" in ctx.all_files:
                return norm
        return ""

    def _resolve_import(self, rel_path: str, spec: str, ctx: RepoContext) -> str:
        if spec.startswith("."):
            base = module_dir_of(rel_path)
            joined = spec if base == "." else f"{base}/{spec}"
            return self._resolve_target(joined, ctx)
        for prefix, target_prefix in ctx.ts_aliases.items():
            if spec.startswith(prefix):
                mapped = target_prefix + spec[len(prefix):]
                return self._resolve_target(mapped, ctx)
        if ctx.ts_base_url:
            resolved = self._resolve_target(f"{ctx.ts_base_url}/{spec}", ctx)
            if resolved:
                return resolved
        # Workspace internal packages (packages/foo or apps/bar)
        parts = spec.split("/")
        if len(parts) >= 2 and parts[0].startswith("@"):
            pkg = parts[1]
            for folder in ("packages", "libs", "apps"):
                cand = f"{folder}/{pkg}"
                if cand in ctx.all_dirs:
                    return cand
                if f"{cand}/src" in ctx.all_dirs:
                    return f"{cand}/src"
        return ""

    def analyze_file(self, rel_path: str, abs_path: Path, ctx: RepoContext) -> FileMetrics:
        text = safe_read_text(abs_path)
        lines = text.splitlines()
        loc = len(lines)
        lower = rel_path.lower()
        is_test = (
            ".test." in lower
            or ".spec." in lower
            or has_test_dir_segment(rel_path)
        )
        debris = is_debris_path(rel_path)
        mod_id = module_dir_of(rel_path)

        imports: Set[str] = set()
        for m in IMPORT_RE.finditer(text):
            spec = m.group(1) or m.group(2) or m.group(3)
            if not spec:
                continue
            resolved = self._resolve_import(rel_path, spec, ctx)
            if resolved and resolved != mod_id:
                imports.add(resolved)

        func_count, max_func_loc, long_funcs = estimate_func_lengths(lines, FUNC_RE)
        classes = CLASS_RE.findall(text)
        type_methods: Dict[str, int] = {}
        if classes and not is_test:
            # Approximate method count on primary class if file defines one main class
            method_cnt = len(re.findall(r"^\s+(?:public|private|protected|async|static)?\s*[a-zA-Z_]\w*\s*\([^)]*\)\s*(?::[^{]+)?\{", text, re.M))
            if method_cnt > 0:
                type_methods[classes[0]] = method_cnt

        silent_errors = len(EMPTY_CATCH_RE.findall(text)) * 3 if not is_test else 0
        escape_hatches = (
            len(TS_ESCAPE_RE.findall(text)) * 3 + len(ANY_RE.findall(text))
            if not is_test
            else 0
        )
        test_funcs = len(TEST_CALL_RE.findall(text)) if is_test else 0
        has_guard = detect_arch_guard(rel_path, text, is_test)

        return FileMetrics(
            rel_path=rel_path,
            module_id=mod_id,
            language="javascript" if abs_path.suffix in {".js", ".jsx", ".mjs", ".cjs"} else self.name,
            loc=loc,
            is_test=is_test,
            is_debris=debris,
            imports=sorted(imports),
            func_count=func_count,
            max_func_loc=max_func_loc,
            long_funcs=long_funcs,
            max_type_methods=max(type_methods.values()) if type_methods else 0,
            max_type_name=classes[0] if type_methods else "",
            type_method_counts=type_methods,
            silent_errors=silent_errors,
            escape_hatches=escape_hatches,
            panic_calls=0,
            todos=count_todos(text),
            test_funcs=test_funcs,
            has_arch_guard=has_guard,
        )
