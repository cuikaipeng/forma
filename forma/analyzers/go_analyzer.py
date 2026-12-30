"""Go static analyzer: go.mod resolution, package imports, receiver god-structs, smells."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import List

from forma.model import FileMetrics

from .base import (
    RepoContext,
    count_todos,
    detect_arch_guard,
    estimate_func_lengths,
    is_debris_path,
    module_dir_of,
    safe_read_text,
)

SINGLE_IMPORT_RE = re.compile(r'^\s*import\s+(?:[A-Za-z0-9_.]+\s+)?"([^"]+)"', re.M)
BLOCK_IMPORT_RE = re.compile(r"import\s*\((.*?)\)", re.S)
QUOTED_RE = re.compile(r'"([^"]+)"')
FUNC_START_RE = re.compile(r"^func\s+")
RECEIVER_RE = re.compile(r"^func\s+\(\s*[A-Za-z0-9_]+\s+\*?([A-Za-z0-9_]+)\s*\)", re.M)
IGNORED_ERR_RE = re.compile(r"_\s*=\s*[A-Za-z0-9_.]+\(")
EMPTY_ERR_RE = re.compile(r"if\s+err\s*!=\s*nil\s*\{\s*\}")
PANIC_RE = re.compile(r"\bpanic\s*\(")
NOLINT_RE = re.compile(r"//\s*nolint\b")
UNSAFE_RE = re.compile(r"\bunsafe\.(?:Pointer|Slice|String)\b")
ANY_RE = re.compile(r"\binterface\{\}")
TEST_FUNC_RE = re.compile(r"^func\s+Test[A-Za-z0-9_]+", re.M)
MOD_LINE_RE = re.compile(r"^\s*module\s+(\S+)", re.M)


class GoAnalyzer:
    name = "go"
    extensions = (".go",)

    def prepare(self, ctx: RepoContext) -> None:
        gomod = ctx.root / "go.mod"
        if gomod.is_file():
            m = MOD_LINE_RE.search(safe_read_text(gomod))
            if m:
                ctx.go_module_path = m.group(1).strip('"')
                ctx.go_module_root = ""
                return
        # Check one level down for monorepos with backend/go.mod
        for rel in sorted(ctx.all_files):
            if rel.endswith("/go.mod") and rel.count("/") <= 2:
                m = MOD_LINE_RE.search(safe_read_text(ctx.root / rel))
                if m:
                    ctx.go_module_path = m.group(1).strip('"')
                    ctx.go_module_root = str(Path(rel).parent.as_posix())
                    return

    def _parse_imports(self, text: str) -> List[str]:
        imports: List[str] = []
        for m in SINGLE_IMPORT_RE.finditer(text):
            imports.append(m.group(1))
        for m in BLOCK_IMPORT_RE.finditer(text):
            for line in m.group(1).splitlines():
                cleaned = re.sub(r"//.*", "", line).strip()
                sm = QUOTED_RE.search(cleaned)
                if sm:
                    imports.append(sm.group(1))
        return imports

    def analyze_file(self, rel_path: str, abs_path: Path, ctx: RepoContext) -> FileMetrics:
        text = safe_read_text(abs_path)
        lines = text.splitlines()
        loc = len(lines)
        is_test = rel_path.endswith("_test.go")
        debris = is_debris_path(rel_path)
        mod_id = module_dir_of(rel_path)

        raw_imports = self._parse_imports(text)
        internal_imports: List[str] = []
        if ctx.go_module_path:
            prefix = ctx.go_module_path + "/"
            for imp in raw_imports:
                if imp.startswith(prefix):
                    target = imp[len(prefix):]
                    if ctx.go_module_root:
                        target = f"{ctx.go_module_root}/{target}"
                    if target != mod_id:
                        internal_imports.append(target)

        func_count, max_func_loc, long_funcs = estimate_func_lengths(lines, FUNC_START_RE)
        receivers = Counter(RECEIVER_RE.findall(text)) if not is_test else Counter()
        top_type, top_cnt = ("", 0)
        if receivers:
            top_type, top_cnt = receivers.most_common(1)[0]

        silent_errors = (
            len(IGNORED_ERR_RE.findall(text)) // 2 + len(EMPTY_ERR_RE.findall(text)) * 3
            if not is_test
            else 0
        )
        escape_hatches = (
            len(NOLINT_RE.findall(text)) * 3
            + len(UNSAFE_RE.findall(text)) * 3
            + len(ANY_RE.findall(text)) // 6
            if not is_test
            else 0
        )
        panic_calls = len(PANIC_RE.findall(text)) if not is_test else 0
        test_funcs = len(TEST_FUNC_RE.findall(text)) if is_test else 0
        has_guard = detect_arch_guard(rel_path, text, is_test) or (
            is_test and "go/parser" in raw_imports and "architecture" in text.lower()
        )

        return FileMetrics(
            rel_path=rel_path,
            module_id=mod_id,
            language=self.name,
            loc=loc,
            is_test=is_test,
            is_debris=debris,
            imports=sorted(set(internal_imports)),
            func_count=func_count,
            max_func_loc=max_func_loc,
            long_funcs=long_funcs,
            max_type_methods=top_cnt,
            max_type_name=top_type,
            type_method_counts=dict(receivers),
            silent_errors=silent_errors,
            escape_hatches=escape_hatches,
            panic_calls=panic_calls,
            todos=count_todos(text),
            test_funcs=test_funcs,
            has_arch_guard=has_guard,
        )
