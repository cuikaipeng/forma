"""Python static analyzer powered by stdlib AST for exact imports and smells."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Dict, List, Set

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

TYPE_IGNORE_RE = re.compile(r"#\s*type:\s*ignore\b|#\s*noqa\b")
ANY_HINT_RE = re.compile(r"\bAny\b")


class PythonAnalyzer:
    name = "python"
    extensions = (".py",)

    def prepare(self, ctx: RepoContext) -> None:
        roots: List[str] = []
        if "src" in ctx.all_dirs:
            roots.append("src")
        roots.append("")
        ctx.py_roots = roots

    def _resolve_dotted(self, dotted: str, ctx: RepoContext) -> str:
        parts = dotted.split(".")
        for root_prefix in ctx.py_roots:
            for cut in range(len(parts), 0, -1):
                candidate = "/".join(parts[:cut])
                if root_prefix:
                    candidate = f"{root_prefix}/{candidate}"
                if candidate in ctx.all_dirs:
                    return candidate
                if f"{candidate}.py" in ctx.all_files:
                    return module_dir_of(f"{candidate}.py")
        return ""

    def _resolve_relative(self, rel_path: str, level: int, module: str, ctx: RepoContext) -> str:
        cur = Path(rel_path).parent
        for _ in range(max(0, level - 1)):
            cur = cur.parent
        base = "" if str(cur) == "." else cur.as_posix()
        if not module:
            return base or "."
        target = f"{base}/{module.replace('.', '/')}" if base else module.replace(".", "/")
        parts = target.split("/")
        for cut in range(len(parts), 0, -1):
            cand = "/".join(parts[:cut])
            if cand in ctx.all_dirs:
                return cand
            if f"{cand}.py" in ctx.all_files:
                return module_dir_of(f"{cand}.py")
        return ""

    def analyze_file(self, rel_path: str, abs_path: Path, ctx: RepoContext) -> FileMetrics:
        text = safe_read_text(abs_path)
        lines = text.splitlines()
        loc = len(lines)
        fname = abs_path.name
        is_test = (
            fname.startswith("test_")
            or fname.endswith("_test.py")
            or fname == "conftest.py"
            or has_test_dir_segment(rel_path)
        )
        debris = is_debris_path(rel_path)
        mod_id = module_dir_of(rel_path)

        imports: Set[str] = set()
        func_count = 0
        max_func_loc = 0
        long_funcs = 0
        type_methods: Dict[str, int] = {}
        silent_errors = 0
        test_funcs = 0

        try:
            tree = ast.parse(text, filename=rel_path)
        except SyntaxError:
            tree = None

        if tree is not None:
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        resolved = self._resolve_dotted(alias.name, ctx)
                        if resolved and resolved != mod_id:
                            imports.add(resolved)
                elif isinstance(node, ast.ImportFrom):
                    if node.level and node.level > 0:
                        resolved = self._resolve_relative(rel_path, node.level, node.module or "", ctx)
                        if resolved and resolved != mod_id:
                            imports.add(resolved)
                    elif node.module:
                        resolved = self._resolve_dotted(node.module, ctx)
                        if resolved and resolved != mod_id:
                            imports.add(resolved)
                        else:
                            for alias in node.names:
                                sub = self._resolve_dotted(f"{node.module}.{alias.name}", ctx)
                                if sub and sub != mod_id:
                                    imports.add(sub)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    func_count += 1
                    end_ln = getattr(node, "end_lineno", node.lineno) or node.lineno
                    flen = max(1, end_ln - node.lineno + 1)
                    if flen > max_func_loc:
                        max_func_loc = flen
                    if flen > 120:
                        long_funcs += 1
                    if is_test and node.name.startswith("test_"):
                        test_funcs += 1
                elif isinstance(node, ast.ClassDef) and not is_test:
                    mcnt = sum(
                        1 for item in node.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                    )
                    if mcnt > 0:
                        type_methods[node.name] = type_methods.get(node.name, 0) + mcnt
                elif isinstance(node, ast.ExceptHandler) and not is_test:
                    # Bare except or swallowing exception with pass/continue/...
                    if node.type is None:
                        silent_errors += 2
                    elif len(node.body) == 1 and isinstance(node.body[0], (ast.Pass, ast.Continue, ast.Expr)):
                        if isinstance(node.body[0], ast.Expr):
                            val = node.body[0].value
                            if isinstance(val, ast.Constant) and val.value is Ellipsis:
                                silent_errors += 2
                        else:
                            silent_errors += 2

        top_type, top_cnt = ("", 0)
        if type_methods:
            top_type, top_cnt = max(type_methods.items(), key=lambda kv: kv[1])

        escape_hatches = (
            len(TYPE_IGNORE_RE.findall(text)) * 2 + len(ANY_HINT_RE.findall(text)) // 4
            if not is_test
            else 0
        )
        has_guard = detect_arch_guard(rel_path, text, is_test)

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
            max_type_methods=top_cnt,
            max_type_name=top_type,
            type_method_counts=type_methods,
            silent_errors=silent_errors,
            escape_hatches=escape_hatches,
            panic_calls=0,
            todos=count_todos(text),
            test_funcs=test_funcs,
            has_arch_guard=has_guard,
        )
