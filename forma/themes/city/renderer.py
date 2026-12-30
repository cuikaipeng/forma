"""City theme renderer: 3D Neon-Rain Cyberpunk Megacity driven by FormaReport IR."""

from __future__ import annotations

from pathlib import Path

from forma.model import FormaReport
from forma.themes.sdk import ThemeInfo, render_html_template

TEMPLATE_PATH = Path(__file__).with_name("template.html")


class CityTheme:
    info = ThemeInfo(
        name="city",
        title="Night City",
        title_zh="3D 夜之城",
        description="Low-angle cyberpunk skyline against a Synthwave Cyber-Sun with obsidian skyscrapers, vertical neon signs, twin-monolith HQ with spinning 3D holo-cube, and orthogonal maglev skyways.",
    )

    def render(self, report: FormaReport, *, embed: bool = False) -> str:
        return render_html_template(
            TEMPLATE_PATH,
            report,
            theme_title=self.info.title_zh,
            embed=embed,
            include_companion=True,
        )
