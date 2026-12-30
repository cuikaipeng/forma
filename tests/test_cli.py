"""End-to-end CLI tests including dogfooding forma on itself."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from forma.cli import main

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestCLI(unittest.TestCase):
    def _run_cli(self, argv: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(argv)
        return code, buf.getvalue()

    def test_dogfood_forma_self_score_and_html(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_galaxy = Path(tmp) / "forma-galaxy.html"
            out_tower = Path(tmp) / "forma-tower.html"
            snap = Path(tmp) / "forma.json"

            code1, out1 = self._run_cli(
                [str(REPO_ROOT), "-t", "galaxy", "-o", str(out_galaxy), "--snapshot", str(snap)]
            )
            self.assertEqual(code1, 0, out1)
            self.assertIn("公理双轴", out1)
            self.assertTrue(out_galaxy.is_file())
            self.assertTrue(snap.is_file())

            data = json.loads(snap.read_text(encoding="utf-8"))
            self.assertEqual(data["summary"]["cycle_count"], 0)
            self.assertGreaterEqual(data["score"]["total"], 90, f"forma self-score dipped: {data['score']}")
            self.assertEqual(data["core_id"], "forma/model")
            self.assertIn("axiomatic", data["score"])

            code2, _ = self._run_cli([str(REPO_ROOT), "-t", "plan", "-o", str(out_tower), "--embed"])
            self.assertEqual(code2, 0)
            self.assertTrue(out_tower.is_file())
            plan_html = out_tower.read_text(encoding="utf-8")
            self.assertIn("is-embed", plan_html)
            self.assertIn("营造舆图", plan_html)

            # timeline subcommand must succeed even on a repo without commits yet
            out_tl = Path(tmp) / "forma-tl.html"
            code_tl, _ = self._run_cli(["timeline", str(REPO_ROOT), "-t", "plan", "-n", "4", "-o", str(out_tl)])
            self.assertEqual(code_tl, 0)
            self.assertTrue(out_tl.is_file())

            # Diffing snapshot against itself must show 0 delta and pass --fail-on-drop
            code3, out3 = self._run_cli(["diff", str(snap), str(REPO_ROOT), "--fail-on-drop"])
            self.assertEqual(code3, 0, out3)
            self.assertIn("平稳", out3)

    def test_themes_subcommand(self) -> None:
        code, out = self._run_cli(["themes"])
        self.assertEqual(code, 0)
        for name in ("galaxy", "tower", "bonsai", "city", "plan"):
            self.assertIn(name, out)


if __name__ == "__main__":
    unittest.main()
