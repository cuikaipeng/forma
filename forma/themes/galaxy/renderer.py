"""Galaxy theme renderer: 3D holographic star system driven by FormaReport IR."""

from __future__ import annotations

from pathlib import Path

from forma.model import FormaReport
from forma.themes.sdk import ThemeInfo, render_html_template

TEMPLATE_PATH = Path(__file__).with_name("template.html")


class GalaxyTheme:
    info = ThemeInfo(
        name="galaxy",
        title="Holographic Galaxy",
        title_zh="3D 全息星系",
        description="Turn modules into luminous stars, dependencies into 3D comet arches, monoliths into red giants, and risks into violet lightning.",
    )

    def render(self, report: FormaReport, *, embed: bool = False) -> str:
        return render_html_template(
            TEMPLATE_PATH,
            report,
            theme_title=self.info.title_zh,
            embed=embed,
            include_companion=True,
        )
