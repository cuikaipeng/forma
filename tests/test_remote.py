"""Tests for remote GitHub/Git URL parsing and ephemeral shallow-clone scanning."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from forma.engine import parse_remote_target, scan_target


class TestRemoteTargets(unittest.TestCase):
    def test_parse_remote_url_variants(self) -> None:
        s1 = parse_remote_target("https://github.com/cuikaipeng/forma")
        self.assertIsNotNone(s1)
        self.assertEqual(s1.clone_url, "https://github.com/cuikaipeng/forma.git")
        self.assertEqual(s1.repo_name, "forma")
        self.assertEqual(s1.display_name, "cuikaipeng/forma")
        self.assertIsNone(s1.ref)

        s2 = parse_remote_target("https://github.com/vercel/next.js/tree/canary")
        self.assertIsNotNone(s2)
        self.assertEqual(s2.clone_url, "https://github.com/vercel/next.js.git")
        self.assertEqual(s2.repo_name, "next.js")
        self.assertEqual(s2.display_name, "vercel/next.js")
        self.assertEqual(s2.ref, "canary")

        s3 = parse_remote_target("git@github.com:zed-industries/zed.git")
        self.assertIsNotNone(s3)
        self.assertEqual(s3.repo_name, "zed")

        s4 = parse_remote_target("cuikaipeng/forma@main")
        self.assertIsNotNone(s4)
        self.assertEqual(s4.clone_url, "https://github.com/cuikaipeng/forma.git")
        self.assertEqual(s4.repo_name, "forma")
        self.assertEqual(s4.ref, "main")

        # Local paths and existing directories must never be mistaken for remote shorthands
        self.assertIsNone(parse_remote_target("."))
        self.assertIsNone(parse_remote_target("./forma"))
        self.assertIsNone(parse_remote_target("/tmp/some-repo"))
        self.assertIsNone(parse_remote_target("forma/model"))

    def test_scan_remote_file_url_with_timeline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            origin = Path(tmp) / "origin-demo.git"
            work = Path(tmp) / "work"
            work.mkdir()
            git_env = {
                "GIT_AUTHOR_NAME": "forma-test",
                "GIT_AUTHOR_EMAIL": "test@forma.local",
                "GIT_COMMITTER_NAME": "forma-test",
                "GIT_COMMITTER_EMAIL": "test@forma.local",
                "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
            }
            subprocess.run(["git", "init", "--bare", str(origin)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "-C", str(work), "init"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "-C", str(work), "remote", "add", "origin", str(origin)], check=True)

            # Commit 1
            (work / "pkg/model").mkdir(parents=True)
            (work / "pkg/model/__init__.py").write_text("", encoding="utf-8")
            (work / "pkg/model/core.py").write_text("class Entity:\n    pass\n" * 12, encoding="utf-8")
            subprocess.run(["git", "-C", str(work), "add", "."], check=True)
            subprocess.run(["git", "-C", str(work), "commit", "-m", "feat: core"], check=True, env=git_env, stdout=subprocess.DEVNULL)

            # Commit 2
            (work / "pkg/api").mkdir(parents=True)
            (work / "pkg/api/__init__.py").write_text("", encoding="utf-8")
            (work / "pkg/api/handler.py").write_text(
                "from pkg.model.core import Entity\ndef handle():\n    return Entity()\n" * 12,
                encoding="utf-8",
            )
            subprocess.run(["git", "-C", str(work), "add", "."], check=True)
            subprocess.run(["git", "-C", str(work), "commit", "-m", "feat: api"], check=True, env=git_env, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "-C", str(work), "push", "-u", "origin", "HEAD:main"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            # Scan via file:// remote URL (both single snapshot & timeline)
            remote_url = origin.resolve().as_uri()
            rep = scan_target(remote_url, ref="main")
            self.assertEqual(rep.summary.repo_name, "origin-demo")
            self.assertEqual(rep.summary.cycle_count, 0)
            self.assertGreaterEqual(rep.summary.displayed_modules, 2)

            rep_tl = scan_target(remote_url, ref="main", include_timeline=True, timeline_frames=4)
            self.assertEqual(len(rep_tl.timeline), 2)
            self.assertLess(rep_tl.timeline[0].prod_loc, rep_tl.timeline[1].prod_loc)


if __name__ == "__main__":
    unittest.main()
