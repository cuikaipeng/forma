"""Tests for pluggable theme registry and galaxy/tower HTML rendering."""

from __future__ import annotations

import unittest
from pathlib import Path

from forma.engine import scan_repository
from forma.model import FormaReport
from forma.themes import ThemeInfo, get_theme, list_themes, register_theme

REPO_ROOT = Path(__file__).resolve().parent.parent


class _DummyTheme:
    info = ThemeInfo(name="dummy_test", title="Dummy", title_zh="测试画风", description="Test custom theme")

    def render(self, report: FormaReport, *, embed: bool = False) -> str:
        return f"<html><body>{report.summary.repo_name}:{embed}</body></html>"


class TestThemes(unittest.TestCase):
    def test_builtin_themes_render_standalone_and_embed(self) -> None:
        report = scan_repository(REPO_ROOT)
        names = {t.name for t in list_themes()}
        expected_themes = ("galaxy", "tower", "bonsai", "city", "plan")
        for expected in expected_themes:
            self.assertIn(expected, names)

        for name in expected_themes:
            theme = get_theme(name)
            standalone_html = theme.render(report, embed=False)
            embed_html = theme.render(report, embed=True)

            self.assertIn("is-standalone", standalone_html)
            self.assertIn("is-embed", embed_html)
            self.assertIn(report.summary.repo_name, standalone_html)
            self.assertNotIn("__FORMA_REPORT_JSON__", standalone_html)
            self.assertNotIn("__FORMA_REPORT_JSON__", embed_html)
            # Embed mode must NOT put external unallowlisted CDNs
            self.assertNotIn("https://cdn.", embed_html)
            # All themes must carry MIT Axiomatic Design data & poster export
            self.assertIn("axiomatic", standalone_html)
            if name == "plan":
                self.assertIn("导出 A1", standalone_html)
                self.assertIn("营造舆图", standalone_html)
            else:
                self.assertIn("导出海报", standalone_html)

    def test_custom_theme_registration(self) -> None:
        register_theme(_DummyTheme())
        resolved = get_theme("dummy_test")
        report = scan_repository(REPO_ROOT)
        self.assertIn("forma:True", resolved.render(report, embed=True))

    def test_unknown_theme_raises(self) -> None:
        with self.assertRaises(KeyError):
            get_theme("nonexistent_theme_xyz")


if __name__ == "__main__":
    unittest.main()
