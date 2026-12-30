"""Theme SDK contract and safe HTML payload injection.

Layer rule: `forma.themes.sdk` depends ONLY on `forma.model`.
Concrete theme packages (`galaxy`, `tower`, etc.) import from `forma.themes.sdk`,
never from `forma.themes`, keeping the module graph strictly acyclic.
"""

from __future__ import annotations

import html
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from forma.model import FormaReport

from .companion import COMPANION_HTML

DATA_PLACEHOLDER = "__FORMA_REPORT_JSON__"
TITLE_PLACEHOLDER = "__FORMA_PAGE_TITLE__"
EMBED_FLAG_PLACEHOLDER = "__FORMA_EMBED_FLAG__"
BODY_CLASS_PLACEHOLDER = "__FORMA_BODY_CLASS__"


@dataclass(frozen=True)
class ThemeInfo:
    """Descriptor metadata for a pluggable forma visual theme."""

    name: str
    title: str
    title_zh: str
    description: str


class ThemeRenderer(Protocol):
    """Contract implemented by every visual theme in `forma/themes/`."""

    info: ThemeInfo

    def render(self, report: FormaReport, *, embed: bool = False) -> str:
        """Render a self-contained interactive HTML document for the given report."""


def render_html_template(
    template_path: Path,
    report: FormaReport,
    *,
    theme_title: str,
    embed: bool = False,
    include_companion: bool = False,
) -> str:
    """Inject serialized FormaReport JSON safely into a theme's HTML template."""
    template = template_path.read_text(encoding="utf-8")
    payload = json.dumps(report.to_dict(), ensure_ascii=False, separators=(",", ":"))
    safe_payload = payload.replace("</", "<\\/")
    page_title = html.escape(f"forma · {report.summary.repo_name} ({theme_title})")
    body_class = "is-embed" if embed else "is-standalone"

    rendered = template.replace(DATA_PLACEHOLDER, safe_payload)
    rendered = rendered.replace(TITLE_PLACEHOLDER, page_title)
    rendered = rendered.replace(EMBED_FLAG_PLACEHOLDER, "true" if embed else "false")
    rendered = rendered.replace(BODY_CLASS_PLACEHOLDER, body_class)
    if include_companion and "</body>" in rendered:
        rendered = rendered.replace("</body>", f"{COMPANION_HTML}\n</body>", 1)
    return rendered


__all__ = ["ThemeInfo", "ThemeRenderer", "render_html_template"]
