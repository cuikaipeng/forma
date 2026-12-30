"""TypeScript / JavaScript static analyzer with workspace, tsconfig & type-only import awareness."""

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

# Strip comments & template literals while keeping single/double quoted strings intact
STRIP_NOISE_RE = re.compile(
    r"""(?P<str>'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*")|(?P<tmpl>`(?:\\.|[^`\\])*`)|(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)"""
)
STATIC_IMPORT_RE = re.compile(
    r"""(?:^|[;\n])\s*(?:import|export)\s+(?!(?:type|function|class|const|let|var|interface|enum|declare|async|abstract)\b)(?:(?P<clause>[\w$*,\s{}]+?)\s+from\s+)?['"](?P<spec>[^'"\n]+)['"]"""
)
DYNAMIC_IMPORT_RE = re.compile(r"""\b(?:require|import)\(\s*['"]([^'"\n]+)['"]\s*\)""")
FUNC_RE = re.compile(
    r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function\s+\w+|(?:const|let)\s+\w+\s*=\s*(?:async\s*)?\([^)]*\)\s*=>)"
)
CLASS_RE = re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+(\w+)")
METHOD_DECL_RE = re.compile(
    r"^\s+(?:(?:public|private|protected|async|static|override|readonly|get|set)\s+)*"
    r"(?!(?:if|for|while|switch|catch|return|else|do|try|with|function|constructor)\b)"
    r"[a-zA-Z_$]\w*\s*(?:<[^>{]*>)?\s*\([^)]*\)\s*(?::[^{=]+)?\{"
)
EMPTY_CATCH_RE = re.compile(r"catch\s*(?:\([^)]*\))?\s*\{\s*(?://[^\n]*)?\s*\}")
TS_ESCAPE_RE = re.compile(r"@ts-ignore|@ts-expect-error|@ts-nocheck|eslint-disable")
ANY_RE = re.compile(r"(?::\s*any\b|\bas\s+any\b|<any>)")
TEST_CALL_RE = re.compile(r"\b(?:it|test|expectType)\s*\(")
JSON_COMMENT_RE = re.compile(r"//.*?$|/\*.*?\*/", re.S | re.M)

TS_EXTS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
MONOREPO_WORKSPACE_THRESHOLD = 3


def _strip_noise(text: str) -> str:
    """Remove comments and template literals so codegen strings never forge imports."""

    def _repl(match: re.Match[str]) -> str:
        if match.group("str") is not None:
            return match.group("str")
        if match.group("tmpl") is not None:
            return '""'
        return " "

    return STRIP_NOISE_RE.sub(_repl, text)


def _is_inline_type_only(clause: str) -> bool:
    """Return True when every named binding in `{ type A, type B }` is type-only."""
    stripped = clause.strip()
    if not (stripped.startswith("{") and stripped.endswith("}")):
        return False
    inner = stripped[1:-1].strip()
    if not inner:
        return False
    specs = [part.strip() for part in inner.split(",") if part.strip()]
    return bool(specs) and all(re.match(r"^type\s+", item) for item in specs)


def _count_class_methods(cleaned_text: str) -> Dict[str, int]:
    """Count top-level methods inside each class body using brace depth."""
    counts: Dict[str, int] = {}
    current_class = ""
    depth = 0
    awaiting_open = False

    for line in cleaned_text.splitlines():
        if not current_class:
            m = CLASS_RE.match(line)
            if m:
                current_class = m.group(1)
                opens = line.count("{")
                closes = line.count("}")
                if opens > 0:
                    depth = opens - closes
                    awaiting_open = False
                    if depth <= 0:
                        current_class = ""
                        depth = 0
                else:
                    awaiting_open = True
            continue

        if awaiting_open:
            opens = line.count("{")
            closes = line.count("}")
            if opens > 0:
                depth = opens - closes
                awaiting_open = False
                if depth <= 0:
                    current_class = ""
                    depth = 0
            continue

        if depth == 1 and METHOD_DECL_RE.match(line):
            counts[current_class] = counts.get(current_class, 0) + 1

        depth += line.count("{") - line.count("}")
        if depth <= 0:
            current_class = ""
            depth = 0

    return counts


def _match_tsconfig_alias(spec: str, alias: str, target: str) -> str:
    """Resolve a tsconfig path pattern (supporting leading, middle, or trailing `*`)."""
    if "*" in alias:
        prefix, suffix = alias.split("*", 1)
        if not spec.startswith(prefix):
            return ""
        if suffix and not spec.endswith(suffix):
            return ""
        end = len(spec) - len(suffix) if suffix else len(spec)
        if end < len(prefix):
            return ""
        captured = spec[len(prefix):end]
        return target.replace("*", captured, 1) if "*" in target else f"{target}{captured}"
    if spec == alias:
        return target
    if spec.startswith(f"{alias}/"):
        return f"{target}{spec[len(alias):]}"
    return ""


class TypeScriptAnalyzer:
    name = "typescript"
    extensions = TS_EXTS

    def prepare(self, ctx: RepoContext) -> None:
        self._load_workspaces(ctx)
        self._load_tsconfig(ctx)

    def _load_workspaces(self, ctx: RepoContext) -> None:
        """Discover outermost named workspace packages via sub-directory package.json files."""
        pkg_files = sorted(
            (rel for rel in ctx.all_files if rel.endswith("/package.json")),
            key=lambda rel: (rel.count("/"), rel),
        )
        registered: List[str] = []
        for rel in pkg_files:
            pkg_dir = module_dir_of(rel)
            if any(pkg_dir.startswith(f"{existing}/") for existing in registered):
                continue
            try:
                data = json.loads(safe_read_text(ctx.root / rel))
            except ValueError:
                continue
            if not isinstance(data, dict):
                continue
            pkg_name = str(data.get("name", "")).strip()
            if not pkg_name:
                continue
            registered.append(pkg_dir)
            ctx.ts_workspaces[pkg_name] = pkg_dir
        ctx.ts_workspace_dirs = registered

    def _load_tsconfig(self, ctx: RepoContext) -> None:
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
                        target = str(targets[0]).lstrip("./")
                        if ctx.ts_base_url and not target.startswith(ctx.ts_base_url):
                            target = posixpath.normpath(f"{ctx.ts_base_url}/{target}")
                        ctx.ts_aliases[str(alias)] = target
            break

    def _workspace_of(self, path_str: str, ctx: RepoContext) -> str:
        """Return the owning workspace package dir if `path_str` lies within one."""
        for pkg_dir in ctx.ts_workspace_dirs:
            if path_str == pkg_dir or path_str.startswith(f"{pkg_dir}/"):
                return pkg_dir
        return ""

    def _collapse_monorepo_target(self, target: str, ctx: RepoContext) -> str:
        if not target:
            return ""
        if len(ctx.ts_workspace_dirs) >= MONOREPO_WORKSPACE_THRESHOLD:
            owner = self._workspace_of(target, ctx)
            if owner:
                return owner
        return target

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

    def _resolve_workspace_spec(self, spec: str, ctx: RepoContext) -> str:
        if not ctx.ts_workspaces:
            return ""
        # Check exact package match first, then subpath exports (longest name wins)
        if spec in ctx.ts_workspaces:
            pkg_dir = ctx.ts_workspaces[spec]
            if len(ctx.ts_workspace_dirs) >= MONOREPO_WORKSPACE_THRESHOLD:
                return pkg_dir
            return f"{pkg_dir}/src" if f"{pkg_dir}/src" in ctx.all_dirs else pkg_dir
        for pkg_name in sorted(ctx.ts_workspaces, key=len, reverse=True):
            if spec.startswith(f"{pkg_name}/"):
                pkg_dir = ctx.ts_workspaces[pkg_name]
                if len(ctx.ts_workspace_dirs) >= MONOREPO_WORKSPACE_THRESHOLD:
                    return pkg_dir
                sub = spec[len(pkg_name) + 1:]
                resolved = self._resolve_target(f"{pkg_dir}/{sub}", ctx) or self._resolve_target(
                    f"{pkg_dir}/src/{sub}", ctx
                )
                return resolved or pkg_dir
        return ""

    def _resolve_import(self, rel_path: str, spec: str, ctx: RepoContext) -> str:
        if spec.startswith("."):
            base = module_dir_of(rel_path)
            joined = spec if base == "." else f"{base}/{spec}"
            return self._collapse_monorepo_target(self._resolve_target(joined, ctx), ctx)

        ws_hit = self._resolve_workspace_spec(spec, ctx)
        if ws_hit:
            return self._collapse_monorepo_target(ws_hit, ctx)

        # Match tsconfig paths (most specific non-wildcard / longest prefix first)
        ordered_aliases = sorted(
            ctx.ts_aliases.items(),
            key=lambda kv: (0 if "*" not in kv[0] else 1, -len(kv[0].split("*", 1)[0])),
        )
        for alias, target in ordered_aliases:
            mapped = _match_tsconfig_alias(spec, alias, target)
            if mapped:
                resolved = self._resolve_target(mapped, ctx)
                if resolved:
                    return self._collapse_monorepo_target(resolved, ctx)

        if ctx.ts_base_url:
            resolved = self._resolve_target(f"{ctx.ts_base_url}/{spec}", ctx)
            if resolved:
                return self._collapse_monorepo_target(resolved, ctx)

        # Fallback for unscanned @scope/pkg monorepo packages
        parts = spec.split("/")
        if len(parts) >= 2 and parts[0].startswith("@"):
            pkg = parts[1]
            for folder in ("packages", "libs", "apps"):
                cand = f"{folder}/{pkg}"
                if cand in ctx.all_dirs:
                    return self._collapse_monorepo_target(cand, ctx)
                if f"{cand}/src" in ctx.all_dirs:
                    return self._collapse_monorepo_target(f"{cand}/src", ctx)
        return ""

    def _extract_imports(self, cleaned: str, rel_path: str, mod_id: str, ctx: RepoContext) -> List[str]:
        imports: Set[str] = set()
        for match in STATIC_IMPORT_RE.finditer(cleaned):
            clause = match.group("clause") or ""
            if clause and _is_inline_type_only(clause):
                continue
            spec = match.group("spec")
            resolved = self._resolve_import(rel_path, spec, ctx)
            if resolved and resolved != mod_id:
                imports.add(resolved)
        for match in DYNAMIC_IMPORT_RE.finditer(cleaned):
            spec = match.group(1)
            resolved = self._resolve_import(rel_path, spec, ctx)
            if resolved and resolved != mod_id:
                imports.add(resolved)
        return sorted(imports)

    def analyze_file(self, rel_path: str, abs_path: Path, ctx: RepoContext) -> FileMetrics:
        text = safe_read_text(abs_path)
        lines = text.splitlines()
        loc = len(lines)
        lower = rel_path.lower()
        is_test = (
            ".test." in lower
            or ".spec." in lower
            or ".test-d." in lower
            or ".spec-d." in lower
            or has_test_dir_segment(rel_path)
        )
        debris = is_debris_path(rel_path)
        raw_mod_id = module_dir_of(rel_path)
        if not debris and len(ctx.ts_workspace_dirs) >= MONOREPO_WORKSPACE_THRESHOLD:
            mod_id = self._workspace_of(raw_mod_id, ctx) or raw_mod_id
        else:
            mod_id = raw_mod_id

        cleaned = _strip_noise(text)
        imports = self._extract_imports(cleaned, rel_path, mod_id, ctx)

        func_count, max_func_loc, long_funcs = estimate_func_lengths(lines, FUNC_RE)
        type_methods = _count_class_methods(cleaned) if not is_test else {}
        top_type_name = ""
        top_type_methods = 0
        if type_methods:
            top_type_name, top_type_methods = max(type_methods.items(), key=lambda kv: kv[1])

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
            imports=imports,
            func_count=func_count,
            max_func_loc=max_func_loc,
            long_funcs=long_funcs,
            max_type_methods=top_type_methods,
            max_type_name=top_type_name,
            type_method_counts=type_methods,
            silent_errors=silent_errors,
            escape_hatches=escape_hatches,
            panic_calls=0,
            todos=count_todos(text),
            test_funcs=test_funcs,
            has_arch_guard=has_guard,
        )
