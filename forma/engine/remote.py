"""Remote Git repository target parser and ephemeral shallow-clone context.

Allows forma to scan online GitHub/GitLab/Gitee/SSH repositories directly
(e.g. `https://github.com/owner/repo`, `https://github.com/owner/repo/tree/main`,
or `owner/repo`) using zero third-party dependencies.
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional, Tuple
from urllib.parse import urlparse

_SHORTHAND_RE = re.compile(
    r"^(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+)(?:@(?P<ref>[A-Za-z0-9._/\-]+))?$"
)
_SSH_SCP_RE = re.compile(
    r"^(?P<user>[A-Za-z0-9_.-]+)@(?P<host>[A-Za-z0-9.-]+):(?P<path>.+)$"
)
_URL_SCHEMES = {"http", "https", "ssh", "git", "file"}


@dataclass(frozen=True)
class RemoteSpec:
    """Normalized remote Git repository specification."""

    clone_url: str
    repo_name: str
    ref: Optional[str] = None
    display_url: str = ""
    display_name: str = ""


def _clean_repo_name(segment: str) -> str:
    name = segment.strip().rstrip("/")
    if name.endswith(".git"):
        name = name[:-4]
    return name or "repo"


def parse_remote_target(target: str) -> Optional[RemoteSpec]:
    """Parse a remote Git URL or `owner/repo` shorthand; return None for local paths."""
    raw = target.strip()
    if not raw or raw in {".", ".."} or raw.startswith(("/", "./", "../", "~")):
        return None

    # Local filesystem paths always take precedence over owner/repo shorthand
    if Path(raw).exists():
        return None

    # 1. Standard URL: https://github.com/owner/repo[/tree/branch] or file:///...
    parsed = urlparse(raw)
    if parsed.scheme.lower() in _URL_SCHEMES and (parsed.netloc or parsed.scheme.lower() == "file"):
        scheme = parsed.scheme.lower()
        path_parts = [p for p in parsed.path.split("/") if p]
        ref: Optional[str] = None

        if scheme in {"http", "https"} and len(path_parts) >= 4 and path_parts[2] in {"tree", "blob"}:
            owner, repo = path_parts[0], _clean_repo_name(path_parts[1])
            ref = "/".join(path_parts[3:])
            clone_url = f"{scheme}://{parsed.netloc}/{owner}/{repo}.git"
            display_url = f"{scheme}://{parsed.netloc}/{owner}/{repo}"
            return RemoteSpec(
                clone_url=clone_url,
                repo_name=repo,
                ref=ref,
                display_url=display_url,
                display_name=f"{owner}/{repo}",
            )

        repo_name = _clean_repo_name(path_parts[-1]) if path_parts else "repo"
        display_name = (
            f"{path_parts[-2]}/{repo_name}"
            if scheme in {"http", "https"} and len(path_parts) >= 2
            else repo_name
        )
        clean_raw = raw.rstrip("/")
        if scheme in {"http", "https"} and not clean_raw.endswith(".git"):
            clone_url = f"{clean_raw}.git"
            display_url = clean_raw
        else:
            clone_url = clean_raw
            display_url = clean_raw[:-4] if clean_raw.endswith(".git") else clean_raw
        return RemoteSpec(
            clone_url=clone_url,
            repo_name=repo_name,
            ref=ref,
            display_url=display_url,
            display_name=display_name,
        )

    # 2. SCP-style SSH URL: git@github.com:owner/repo.git
    m_ssh = _SSH_SCP_RE.match(raw)
    if m_ssh:
        parts = [p for p in m_ssh.group("path").split("/") if p]
        repo_name = _clean_repo_name(parts[-1]) if parts else "repo"
        display_name = f"{parts[-2]}/{repo_name}" if len(parts) >= 2 else repo_name
        return RemoteSpec(
            clone_url=raw,
            repo_name=repo_name,
            display_url=raw,
            display_name=display_name,
        )

    # 3. GitHub shorthand: owner/repo or owner/repo@ref
    m_short = _SHORTHAND_RE.match(raw)
    if m_short:
        owner = m_short.group("owner")
        repo = _clean_repo_name(m_short.group("repo"))
        ref = m_short.group("ref")
        return RemoteSpec(
            clone_url=f"https://github.com/{owner}/{repo}.git",
            repo_name=repo,
            ref=ref,
            display_url=f"https://github.com/{owner}/{repo}",
            display_name=f"{owner}/{repo}",
        )

    return None


def _clone_remote(spec: RemoteSpec, dest: Path, *, depth: int, ref_override: Optional[str]) -> None:
    effective_ref = ref_override or spec.ref
    cmd = ["git", "clone", "--quiet", "--single-branch"]
    if depth > 0:
        cmd.extend(["--depth", str(depth)])
    if effective_ref:
        cmd.extend(["--branch", effective_ref])
    cmd.extend(["--", spec.clone_url, str(dest)])

    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            env=env,
            timeout=180,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("`git` executable is required to scan remote repositories.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Timed out cloning remote repository: {spec.display_url or spec.clone_url}") from exc

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip().splitlines()
        detail = err[-1] if err else f"git exited with code {proc.returncode}"
        raise RuntimeError(f"Failed to clone '{spec.display_url or spec.clone_url}': {detail}")


@contextmanager
def resolve_target(
    target: str,
    *,
    include_timeline: bool = False,
    timeline_depth: int = 160,
    ref_override: Optional[str] = None,
) -> Iterator[Tuple[Path, Optional[RemoteSpec]]]:
    """Yield `(local_repo_path, remote_spec_or_None)`, cleaning up temp clones automatically."""
    spec = parse_remote_target(target)
    if spec is None:
        yield Path(target).resolve(), None
        return

    depth = max(20, timeline_depth) if include_timeline else 1
    with tempfile.TemporaryDirectory(prefix="forma_remote_") as tmp_dir:
        dest = Path(tmp_dir) / spec.repo_name
        _clone_remote(spec, dest, depth=depth, ref_override=ref_override)
        yield dest, spec
