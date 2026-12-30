"""Tests for graph construction, Tarjan cycle detection, scoring, layout, and diffing."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from forma.engine import diff_reports, find_cycles, scan_repository
from forma.model import DepEdge, FormaReport, NodeStatus


class TestEngine(unittest.TestCase):
    def test_tarjan_cycle_detection(self) -> None:
        edges = [
            DepEdge("a", "b"),
            DepEdge("b", "c"),
            DepEdge("c", "a"),
            DepEdge("d", "a"),
        ]
        cycles = find_cycles(["a", "b", "c", "d"], edges)
        self.assertEqual(len(cycles), 1)
        self.assertEqual(cycles[0].members, ["a", "b", "c"])

    def test_clean_repo_scores_higher_than_cyclic_bloated_repo(self) -> None:
        with tempfile.TemporaryDirectory() as clean_dir, tempfile.TemporaryDirectory() as messy_dir:
            # Clean modular Python repo with tests + arch guard
            c = Path(clean_dir)
            for mod in ("app/model", "app/service", "app/api"):
                (c / mod).mkdir(parents=True)
                (c / mod / "__init__.py").write_text("", encoding="utf-8")
            (c / "app/model/types.py").write_text("class Order:\n    pass\n" * 20, encoding="utf-8")
            (c / "app/service/logic.py").write_text(
                "from app.model.types import Order\n" + "def handle(x):\n    return x\n" * 25,
                encoding="utf-8",
            )
            (c / "app/api/routes.py").write_text(
                "from app.service.logic import handle\nfrom app.model.types import Order\n" + "def route():\n    return handle(1)\n" * 20,
                encoding="utf-8",
            )
            (c / "tests").mkdir()
            (c / "tests/test_arch.py").write_text(
                "from app.model import types\nfrom app.service import logic\nfrom app.api import routes\n"
                "def test_architecture_guard():\n    assert True  # architecture violation check\n"
                "def test_logic():\n    assert logic.handle(1) == 1\n",
                encoding="utf-8",
            )

            # Messy repo with cycle + huge untested god file + silent excepts
            m = Path(messy_dir)
            for mod in ("bad/a", "bad/b"):
                (m / mod).mkdir(parents=True)
                (m / mod / "__init__.py").write_text("", encoding="utf-8")
            huge_body = "\n".join(
                f"def f{i}():\n    try:\n        return {i}\n    except:\n        pass" for i in range(420)
            )
            (m / "bad/a/god.py").write_text("from bad.b import helper\n" + huge_body + "\n", encoding="utf-8")
            (m / "bad/b/helper.py").write_text("from bad.a import god\nx = 1\n" * 50, encoding="utf-8")

            clean_rep = scan_repository(c)
            messy_rep = scan_repository(m)

            self.assertEqual(clean_rep.summary.cycle_count, 0)
            self.assertGreaterEqual(clean_rep.score.total, 85)
            self.assertGreater(messy_rep.summary.cycle_count, 0)
            self.assertGreater(clean_rep.score.total - messy_rep.score.total, 25)
            self.assertTrue(any(n.status == NodeStatus.CYCLE for n in messy_rep.nodes))

            # Round-trip JSON serialization (including MIT Axiomatic Design & semantic roles)
            self.assertIsNotNone(clean_rep.score.axiomatic)
            self.assertGreater(clean_rep.score.axiomatic.independence, messy_rep.score.axiomatic.independence)
            self.assertGreater(clean_rep.score.axiomatic.information_quality, messy_rep.score.axiomatic.information_quality)
            roles = {n.id: n.role for n in clean_rep.nodes}
            self.assertEqual(roles.get(clean_rep.core_id), "core")

            rehydrated = FormaReport.from_dict(clean_rep.to_dict())
            self.assertEqual(rehydrated.score.total, clean_rep.score.total)
            self.assertEqual(len(rehydrated.nodes), len(clean_rep.nodes))
            self.assertEqual(rehydrated.score.axiomatic.independence, clean_rep.score.axiomatic.independence)

            # Diffing clean -> messy must detect negative delta and degradation
            diff = diff_reports(clean_rep, messy_rep)
            self.assertLess(diff.score_delta, 0)
            self.assertGreater(diff.cycle_delta, 0)

    def test_git_timeline_tracks_multi_commit_evolution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            git_env = {
                "GIT_AUTHOR_NAME": "forma-test",
                "GIT_AUTHOR_EMAIL": "test@forma.local",
                "GIT_COMMITTER_NAME": "forma-test",
                "GIT_COMMITTER_EMAIL": "test@forma.local",
                "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
            }
            subprocess.run(["git", "-C", str(repo), "init"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            # Commit 1: small clean core
            (repo / "app/model").mkdir(parents=True)
            (repo / "app/model/__init__.py").write_text("", encoding="utf-8")
            (repo / "app/model/types.py").write_text("class Item:\n    pass\n" * 10, encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "feat: core model"], check=True, env=git_env, stdout=subprocess.DEVNULL)

            # Commit 2: add ui + store layers
            (repo / "app/ui").mkdir(parents=True)
            (repo / "app/ui/__init__.py").write_text("", encoding="utf-8")
            (repo / "app/ui/view.py").write_text("from app.model.types import Item\ndef render():\n    return Item()\n" * 15, encoding="utf-8")
            (repo / "app/store").mkdir(parents=True)
            (repo / "app/store/__init__.py").write_text("", encoding="utf-8")
            (repo / "app/store/db.py").write_text("from app.model.types import Item\ndef save(x):\n    return x\n" * 15, encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "feat: add ui and store"], check=True, env=git_env, stdout=subprocess.DEVNULL)

            report = scan_repository(repo, include_timeline=True, timeline_frames=5)
            self.assertEqual(len(report.timeline), 2)
            self.assertLess(report.timeline[0].prod_loc, report.timeline[1].prod_loc)
            self.assertIn("core model", report.timeline[0].message)
            self.assertIn("ui and store", report.timeline[1].message)
            rehydrated = FormaReport.from_dict(report.to_dict())
            self.assertEqual(len(rehydrated.timeline), 2)

    def test_ts_monorepo_has_zero_fake_cycles_and_high_shield_ratio(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for pkg, name in (("shared", "@mono/shared"), ("core", "@mono/core"), ("web", "@mono/web")):
                (root / f"packages/{pkg}/src").mkdir(parents=True)
                (root / f"packages/{pkg}/__tests__").mkdir(parents=True)
                (root / f"packages/{pkg}/package.json").write_text(f'{{"name": "{name}"}}', encoding="utf-8")
                (root / f"packages/{pkg}/index.js").write_text("module.exports = {}\n", encoding="utf-8")
                (root / f"packages/{pkg}/__tests__/basic.spec.ts").write_text(
                    f"import * as mod from '{name}'\ntest('works', () => {{ expect(mod).toBeDefined() }})\n",
                    encoding="utf-8",
                )
            (root / "packages/shared/src/index.ts").write_text(
                "import type { Core } from '@mono/core'\nexport const ok = (x: Core) => x\n" * 15,
                encoding="utf-8",
            )
            (root / "packages/core/src/index.ts").write_text(
                "import { ok } from '@mono/shared'\nexport interface Core { id: number }\nexport const run = () => ok({ id: 1 })\n" * 15,
                encoding="utf-8",
            )
            (root / "packages/web/src/index.ts").write_text(
                "import { run } from '@mono/core'\nimport { ok } from '@mono/shared'\nexport const boot = () => ok(run())\n" * 15,
                encoding="utf-8",
            )

            rep = scan_repository(root)
            self.assertEqual(rep.summary.cycle_count, 0)
            self.assertEqual(rep.core_id, "packages/shared")
            self.assertGreaterEqual(rep.summary.shield_ratio, 0.99)
            self.assertGreaterEqual(rep.score.total, 88)


if __name__ == "__main__":
    unittest.main()
