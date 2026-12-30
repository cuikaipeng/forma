"""Bonsai theme renderer: 3D Bioluminescent World-Tree driven by FormaReport IR."""

from __future__ import annotations

from pathlib import Path

from forma.model import FormaReport
from forma.themes.sdk import ThemeInfo, render_html_template

TEMPLATE_PATH = Path(__file__).with_name("template.html")


class BonsaiTheme:
    info = ThemeInfo(
        name="bonsai",
        title="World-Tree Island",
        title_zh="3D 圣树灵岛",
        description="Floating mossy sanctuary island with waterfalls, sculpted wooden trunk, sunlit god-rays, painterly foliage clouds, drooping amber burls, and leafless crimson blight.",
    )

    def render(self, report: FormaReport, *, embed: bool = False) -> str:
        return render_html_template(
            TEMPLATE_PATH,
            report,
            theme_title=self.info.title_zh,
            embed=embed,
            include_companion=True,
        )
