"""Theme renderer for the Chinese Classical Architectural Drafting Plan (`plan`)."""

from __future__ import annotations

from pathlib import Path

from forma.model import FormaReport
from forma.themes.sdk import ThemeInfo, render_html_template

_TEMPLATE_PATH = Path(__file__).with_name("template.html")


class PlanTheme:
    """Renders any FormaReport as a Song-dynasty Xuan-paper architectural blueprint."""

    info = ThemeInfo(
        name="plan",
        title="Classical Chinese Architectural Plan",
        title_zh="古建营造舆图",
        description="Song-dynasty Xuan-paper ink-and-watercolor blueprint with semantic Chinese architecture, jade moat, crimson seal, MIT Axiomatic Design gauge, Git timeline, and A1 PNG export.",
    )

    def render(self, report: FormaReport, *, embed: bool = False) -> str:
        return render_html_template(
            _TEMPLATE_PATH,
            report,
            theme_title=self.info.title_zh,
            embed=embed,
        )
