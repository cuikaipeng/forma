"""Dependency graph aggregation, test-shield attribution, rollup, and Tarjan SCC."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

from forma.model import CycleGroup, DepEdge, FileMetrics, ModuleNode

MAX_DISPLAY_MODULES = 48
CORE_NAME_HINTS = ("model", "models", "core", "domain", "types", "schema", "kernel", "primitives", "base", "shared")


@dataclass
class GraphResult:
    """Intermediate graph bundle passed from graph builder to scoring & layout."""

    nodes: List[ModuleNode]
    edges: List[DepEdge]
    cycles: List[CycleGroup]
    core_id: str
    raw_module_count: int
    has_arch_guard: bool
    languages: Dict[str, int] = field(default_factory=dict)
    prod_files: int = 0
    prod_loc: int = 0
    test_files: int = 0
    test_loc: int = 0
    test_funcs: int = 0
    debris_files: int = 0
    debris_loc: int = 0


def _short_label(mod_id: str) -> str:
    if mod_id == ".":
        return "root"
    parts = [p for p in mod_id.split("/") if p]
    if len(parts) == 1:
        return parts[0]
    if parts[-1] in {"src", "lib", "internal"} and len(parts) >= 2:
        return "/".join(parts[-2:])
    if len(parts) >= 2 and parts[-2] in {"core", "cmd", "apps", "pkg", "packages", "Sources", "themes"}:
        return "/".join(parts[-2:])
    return parts[-1]


def find_cycles(node_ids: List[str], edges: List[DepEdge]) -> List[CycleGroup]:
    """Run Tarjan's strongly connected components algorithm to detect all cycles."""
    adj: Dict[str, List[str]] = defaultdict(list)
    self_loops: Set[str] = set()
    for e in edges:
        if e.source == e.target:
            self_loops.add(e.source)
        else:
            adj[e.source].append(e.target)

    index = 0
    indices: Dict[str, int] = {}
    lowlink: Dict[str, int] = {}
    stack: List[str] = []
    on_stack: Set[str] = set()
    sccs: List[List[str]] = []

    def strongconnect(v: str) -> None:
        nonlocal index
        indices[v] = index
        lowlink[v] = index
        index += 1
        stack.append(v)
        on_stack.add(v)

        for w in adj.get(v, ()):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])

        if lowlink[v] == indices[v]:
            comp: List[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1 or (len(comp) == 1 and comp[0] in self_loops):
                sccs.append(sorted(comp))

    for nid in sorted(node_ids):
        if nid not in indices:
            strongconnect(nid)

    sccs.sort(key=lambda c: (-len(c), c[0]))
    return [CycleGroup(members=c) for c in sccs]


def _pick_core(nodes: List[ModuleNode]) -> str:
    """Pick the most foundational non-debris module to anchor the visual center."""
    candidates = [n for n in nodes if not n.is_debris]
    if not candidates:
        return nodes[0].id if nodes else ""

    def score_core(n: ModuleNode) -> Tuple[float, int, int, str]:
        hint_bonus = 0.0
        parts = [p.lower() for p in n.id.split("/")]
        if any(p in CORE_NAME_HINTS for p in parts):
            hint_bonus += 6.0
        if parts[-1] in {"model", "models", "domain", "schema", "types", "kernel"}:
            hint_bonus += 5.0
        if "core" in parts:
            hint_bonus += 3.0
        # Strong preference for zero-out-degree foundations that many others depend on
        foundation = n.in_degree * 3.5 - n.out_degree * 2.2
        if n.out_degree == 0 and n.in_degree > 0:
            foundation += 12.0
        if n.in_cycle:
            foundation -= 10.0
        if n.loc > 12000 and n.out_degree > 8:
            foundation -= 18.0
        return (foundation + hint_bonus, n.in_degree, -n.out_degree, n.id)

    best = max(candidates, key=score_core)
    return best.id


def _rollup_module_id(mod_id: str, keep_exact: Set[str]) -> str:
    if mod_id in keep_exact or mod_id == ".":
        return mod_id
    parts = mod_id.split("/")
    if len(parts) <= 2:
        return mod_id
    return "/".join(parts[:2])


def _compute_depths(core_id: str, nodes: List[ModuleNode], edges: List[DepEdge]) -> None:
    """Assign concentric ring depth (0 = core, 1 = direct core layer, 2+ = outer)."""
    if not core_id:
        return
    rev: Dict[str, List[str]] = defaultdict(list)
    fwd: Dict[str, List[str]] = defaultdict(list)
    for e in edges:
        rev[e.target].append(e.source)
        fwd[e.source].append(e.target)

    dist: Dict[str, int] = {core_id: 0}
    q: deque[str] = deque([core_id])
    while q:
        cur = q.popleft()
        for nxt in rev.get(cur, ()):
            if nxt not in dist:
                dist[nxt] = dist[cur] + 1
                q.append(nxt)
    # Fallback undirected traversal for disconnected components
    q = deque(dist.keys())
    while q:
        cur = q.popleft()
        for nxt in fwd.get(cur, []) + rev.get(cur, []):
            if nxt not in dist:
                dist[nxt] = dist[cur] + 1
                q.append(nxt)

    for n in nodes:
        if n.id == core_id:
            n.depth = 0
        elif n.id in dist:
            n.depth = min(3, dist[n.id])
        else:
            n.depth = 2


def build_graph(files: List[FileMetrics]) -> GraphResult:
    """Aggregate FileMetrics into a clean ModuleNode graph with cycles & test shields."""
    if not files:
        return GraphResult(
            nodes=[],
            edges=[],
            cycles=[],
            core_id="",
            raw_module_count=0,
            has_arch_guard=False,
        )

    lang_loc: Counter[str] = Counter()
    prod_files_cnt = 0
    prod_loc_cnt = 0
    test_files_cnt = 0
    test_loc_cnt = 0
    test_funcs_cnt = 0
    debris_files_cnt = 0
    debris_loc_cnt = 0
    repo_arch_guard = False

    # Bucket production/debris files by raw module_id
    mod_buckets: Dict[str, List[FileMetrics]] = defaultdict(list)
    test_files_list: List[FileMetrics] = []

    for fm in files:
        if fm.has_arch_guard:
            repo_arch_guard = True
        if fm.is_test:
            test_files_cnt += 1
            test_loc_cnt += fm.loc
            test_funcs_cnt += max(1, fm.test_funcs)
            test_files_list.append(fm)
            continue

        if fm.is_debris:
            debris_files_cnt += 1
            debris_loc_cnt += fm.loc
        else:
            prod_files_cnt += 1
            prod_loc_cnt += fm.loc
            lang_loc[fm.language] += fm.loc

        mod_buckets[fm.module_id].append(fm)

    # Check if module count requires rollup (> MAX_DISPLAY_MODULES non-debris modules)
    raw_prod_mods = [m for m, flist in mod_buckets.items() if not all(f.is_debris for f in flist)]
    raw_module_count = len(mod_buckets)
    remap: Dict[str, str] = {m: m for m in mod_buckets}

    if len(raw_prod_mods) > MAX_DISPLAY_MODULES:
        ranked = sorted(
            raw_prod_mods,
            key=lambda m: sum(f.loc for f in mod_buckets[m]),
            reverse=True,
        )
        keep_exact = set(ranked[:12])
        for m in list(mod_buckets.keys()):
            remap[m] = _rollup_module_id(m, keep_exact)

    # Re-bucket using remap
    grouped: Dict[str, List[FileMetrics]] = defaultdict(list)
    for m, flist in mod_buckets.items():
        grouped[remap[m]].extend(flist)

    def resolve_mod(target: str) -> str:
        if target in remap:
            return remap[target]
        # Try ancestor match if an import pointed to a nested sub-package
        parts = target.split("/")
        for cut in range(len(parts) - 1, 0, -1):
            cand = "/".join(parts[:cut])
            if cand in remap:
                return remap[cand]
        return ""

    # Build ModuleNode skeletons
    nodes_by_id: Dict[str, ModuleNode] = {}
    edge_weights: Counter[Tuple[str, str]] = Counter()

    for mod_id in sorted(grouped.keys()):
        flist = grouped[mod_id]
        langs = Counter(f.language for f in flist)
        primary_lang = langs.most_common(1)[0][0]
        is_debris = all(f.is_debris for f in flist)
        loc = sum(f.loc for f in flist)
        max_f = max(flist, key=lambda f: f.loc)
        oversized = sum(1 for f in flist if f.loc >= 500)
        long_funcs = sum(f.long_funcs for f in flist)

        # Aggregate cross-file type method counts (e.g. Go receiver structs)
        type_totals: Counter[str] = Counter()
        for f in flist:
            for tname, cnt in f.type_method_counts.items():
                type_totals[tname] += cnt
        top_tname, top_tcnt = ("", 0)
        if type_totals:
            top_tname, top_tcnt = type_totals.most_common(1)[0]

        inline_test_funcs = sum(f.test_funcs for f in flist)

        nodes_by_id[mod_id] = ModuleNode(
            id=mod_id,
            label=_short_label(mod_id),
            language=primary_lang,
            loc=loc,
            files=len(flist),
            test_files=1 if inline_test_funcs > 0 else 0,
            test_funcs=inline_test_funcs,
            max_file_loc=max_f.loc,
            max_file=max_f.rel_path,
            oversized_files=oversized,
            long_funcs=long_funcs,
            max_type_methods=top_tcnt,
            max_type_name=top_tname,
            silent_errors=sum(f.silent_errors for f in flist),
            escape_hatches=sum(f.escape_hatches for f in flist),
            panic_calls=sum(f.panic_calls for f in flist),
            todos=sum(f.todos for f in flist),
            is_debris=is_debris,
        )

        # Collect directed internal edges (skip debris -> prod edges)
        if not is_debris:
            for f in flist:
                for imp in f.imports:
                    dst = resolve_mod(imp)
                    if dst and dst != mod_id and dst in grouped and not all(x.is_debris for x in grouped[dst]):
                        edge_weights[(mod_id, dst)] += 1

    # Attribute test shields: colocated tests, sibling pkg/__tests__ -> pkg/src, and dedicated tests/
    for tf in test_files_list:
        tfuncs = max(1, tf.test_funcs)
        colocated = resolve_mod(tf.module_id)
        if not colocated:
            parts = tf.module_id.split("/")
            for cut in range(len(parts) - 1, 0, -1):
                anc = "/".join(parts[:cut])
                for suffix in ("src", "lib"):
                    cand = f"{anc}/{suffix}"
                    if cand in remap:
                        colocated = remap[cand]
                        break
                if colocated:
                    break
        if colocated and colocated in nodes_by_id:
            node = nodes_by_id[colocated]
            node.test_files += 1
            node.test_funcs += tfuncs
            if tf.has_arch_guard:
                node.has_arch_guard = True
            continue

        # Separate test folder: credit all production modules imported by this test file
        credited: Set[str] = set()
        for imp in tf.imports:
            dst = resolve_mod(imp)
            if dst and dst in nodes_by_id and not nodes_by_id[dst].is_debris:
                credited.add(dst)
        for dst in credited:
            node = nodes_by_id[dst]
            node.test_files += 1
            node.test_funcs += max(1, tfuncs // max(1, len(credited)))
            if tf.has_arch_guard:
                node.has_arch_guard = True

    edges = [
        DepEdge(source=src, target=dst, weight=w)
        for (src, dst), w in sorted(edge_weights.items())
    ]

    for e in edges:
        nodes_by_id[e.source].out_degree += 1
        nodes_by_id[e.target].in_degree += 1

    nodes = list(nodes_by_id.values())
    cycles = find_cycles([n.id for n in nodes], edges)
    cycle_members = {m for cg in cycles for m in cg.members}
    for n in nodes:
        if n.id in cycle_members:
            n.in_cycle = True

    core_id = _pick_core(nodes)
    _compute_depths(core_id, nodes, edges)

    # Order nodes cleanly: core first, then inner, outer, hotspots, debris
    nodes.sort(key=lambda n: (0 if n.id == core_id else 1, 1 if n.is_debris else 0, n.depth, n.id))

    return GraphResult(
        nodes=nodes,
        edges=edges,
        cycles=cycles,
        core_id=core_id,
        raw_module_count=raw_module_count,
        has_arch_guard=repo_arch_guard,
        languages=dict(lang_loc.most_common()),
        prod_files=prod_files_cnt,
        prod_loc=prod_loc_cnt,
        test_files=test_files_cnt,
        test_loc=test_loc_cnt,
        test_funcs=test_funcs_cnt,
        debris_files=debris_files_cnt,
        debris_loc=debris_loc_cnt,
    )
