"""Tower theme renderer: 3D architectural skyline / citadel driven by FormaReport IR."""

from __future__ import annotations

from pathlib import Path

from forma.model import FormaReport
from forma.themes.sdk import ThemeInfo, render_html_template

TEMPLATE_PATH = Path(__file__).with_name("template.html")


class TowerTheme:
    info = ThemeInfo(
        name="tower",
        title="Holographic Citadel",
        title_zh="3D 全息建筑群",
        description="Turn clean cores into crystal spires with deep foundation pylons, satellites into glass pavilions, monoliths into leaning megablocks, and cycles into tension cables.",
    )

    def render(self, report: FormaReport, *, embed: bool = False) -> str:
        return render_html_template(
            TEMPLATE_PATH,
            report,
            theme_title=self.info.title_zh,
            embed=embed,
            include_companion=True,
        )
