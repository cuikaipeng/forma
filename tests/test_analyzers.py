"""Unit tests for multi-language static analyzers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from forma.analyzers import scan_files


class TestAnalyzers(unittest.TestCase):
    def test_go_analyzer_imports_and_god_struct(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "go.mod").write_text("module example.com/demo\n\ngo 1.22\n", encoding="utf-8")
            (root / "core/model").mkdir(parents=True)
            (root / "core/model/types.go").write_text("package model\ntype User struct { ID string }\n", encoding="utf-8")
            (root / "app").mkdir()
            methods = "\n".join(f"func (a *App) M{i}() {{ _ = doWork() }}" for i in range(6))
            (root / "app/main.go").write_text(
                'package main\nimport (\n\t"example.com/demo/core/model"\n)\ntype App struct{}\n' + methods + "\n",
                encoding="utf-8",
            )
            (root / "core/deps_test.go").write_text(
                'package core_test\nimport ("go/parser"; "testing")\nfunc TestArch(t *testing.T) { _ = "architecture violation" }\n',
                encoding="utf-8",
            )

            files, _ = scan_files(root)
            by_rel = {f.rel_path: f for f in files}
            self.assertIn("core/model", by_rel["app/main.go"].imports)
            self.assertEqual(by_rel["app/main.go"].type_method_counts.get("App"), 6)
            self.assertEqual(by_rel["app/main.go"].silent_errors, 3)
            self.assertTrue(by_rel["core/deps_test.go"].has_arch_guard)

    def test_python_analyzer_ast_imports_and_silent_except(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pkg/core").mkdir(parents=True)
            (root / "pkg/core/__init__.py").write_text("", encoding="utf-8")
            (root / "pkg/core/data.py").write_text("VALUE = 1\n", encoding="utf-8")
            (root / "pkg/app").mkdir(parents=True)
            (root / "pkg/app/run.py").write_text(
                "from pkg.core.data import VALUE\n\ndef run():\n    try:\n        return VALUE\n    except:\n        pass\n",
                encoding="utf-8",
            )

            files, _ = scan_files(root)
            by_rel = {f.rel_path: f for f in files}
            self.assertIn("pkg/core", by_rel["pkg/app/run.py"].imports)
            self.assertGreaterEqual(by_rel["pkg/app/run.py"].silent_errors, 2)

    def test_typescript_analyzer_aliases_and_escapes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tsconfig.json").write_text(
                '{"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"]}}}',
                encoding="utf-8",
            )
            (root / "src/domain").mkdir(parents=True)
            (root / "src/domain/user.ts").write_text("export interface User { id: string }\n", encoding="utf-8")
            (root / "src/ui").mkdir(parents=True)
            (root / "src/ui/view.tsx").write_text(
                "import { User } from '@/domain/user';\n// @ts-ignore\nexport function View(x: any) { try { return x; } catch (e) {} }\n",
                encoding="utf-8",
            )

            files, _ = scan_files(root)
            by_rel = {f.rel_path: f for f in files}
            self.assertIn("src/domain", by_rel["src/ui/view.tsx"].imports)
            self.assertGreater(by_rel["src/ui/view.tsx"].escape_hatches, 0)
            self.assertGreater(by_rel["src/ui/view.tsx"].silent_errors, 0)

    def test_typescript_monorepo_workspaces_type_only_and_class_methods(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tsconfig.json").write_text(
                '{"compilerOptions": {"paths": {"@demo/*": ["./packages/*/src"]}}}',
                encoding="utf-8",
            )
            for pkg, name in (("shared", "@demo/shared"), ("core", "@demo/core"), ("app", "@demo/app")):
                (root / f"packages/{pkg}/src").mkdir(parents=True)
                (root / f"packages/{pkg}/__tests__").mkdir(parents=True)
                (root / f"packages/{pkg}/package.json").write_text(f'{{"name": "{name}"}}', encoding="utf-8")
                (root / f"packages/{pkg}/index.js").write_text("module.exports = {}\n", encoding="utf-8")

            # Type-only reverse import + comment/template-string fake import must NOT create edges
            (root / "packages/shared/src/index.ts").write_text(
                "import type { CoreThing } from '@demo/core'\n"
                "// import { ghost } from '@demo/app'\n"
                "export const tpl = `\\nimport { fake } from '@demo/app'\\n`\n"
                "export const util = (x: CoreThing) => x\n",
                encoding="utf-8",
            )
            # Class with 2 real methods plus if/for blocks must report 2 methods, not control flow
            (root / "packages/core/src/engine.ts").write_text(
                "import { util } from '@demo/shared'\n"
                "export class Engine {\n"
                "  run(xs: number[]) {\n"
                "    for (const x of xs) {\n"
                "      if (x > 0) {\n"
                "        util(x)\n"
                "      }\n"
                "    }\n"
                "  }\n"
                "  stop() {}\n"
                "}\n",
                encoding="utf-8",
            )
            (root / "packages/app/src/main.ts").write_text(
                "import { Engine } from '@demo/core'\nexport const e = new Engine()\n",
                encoding="utf-8",
            )
            (root / "packages/core/__tests__/engine.spec.ts").write_text(
                "import { Engine } from '@demo/core'\ntest('ok', () => { new Engine() })\n",
                encoding="utf-8",
            )
            (root / "packages-private/dts-test").mkdir(parents=True)
            (root / "packages-private/dts-test/types.test-d.ts").write_text(
                "import { Engine } from '@demo/core'\nexpectType<Engine>(new Engine())\n",
                encoding="utf-8",
            )

            files, _ = scan_files(root)
            by_rel = {f.rel_path: f for f in files}
            self.assertEqual(by_rel["packages/shared/src/index.ts"].module_id, "packages/shared")
            self.assertEqual(by_rel["packages/shared/index.js"].module_id, "packages/shared")
            self.assertEqual(by_rel["packages/shared/src/index.ts"].imports, [])
            self.assertEqual(by_rel["packages/core/src/engine.ts"].imports, ["packages/shared"])
            self.assertEqual(by_rel["packages/core/src/engine.ts"].type_method_counts.get("Engine"), 2)
            self.assertTrue(by_rel["packages-private/dts-test/types.test-d.ts"].is_test)
            self.assertTrue(by_rel["packages/core/__tests__/engine.spec.ts"].is_test)

    def test_swift_and_rust_analyzers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "apps/ios/Sources/Core").mkdir(parents=True)
            (root / "apps/ios/Sources/Core/Repo.swift").write_text("import Foundation\nfinal class Repo {}\n", encoding="utf-8")
            (root / "apps/ios/Sources/Features/Editor").mkdir(parents=True)
            (root / "apps/ios/Sources/Features/Editor/Edit.swift").write_text(
                "import Foundation\nfunc work() { let x = try! run() }\n", encoding="utf-8"
            )
            (root / "Cargo.toml").write_text('[package]\nname = "demo_rs"\n', encoding="utf-8")
            (root / "src/core").mkdir(parents=True)
            (root / "src/core/mod.rs").write_text("pub fn ok() {}\n", encoding="utf-8")
            (root / "src/app").mkdir(parents=True)
            (root / "src/app/main.rs").write_text(
                "use crate::core::ok;\nfn main() { let _ = Some(1).unwrap(); }\n#[test]\nfn t_one() {}\n",
                encoding="utf-8",
            )

            files, _ = scan_files(root)
            by_rel = {f.rel_path: f for f in files}
            self.assertEqual(by_rel["apps/ios/Sources/Features/Editor/Edit.swift"].module_id, "apps/ios/Sources/Features")
            self.assertIn("apps/ios/Sources/Core", by_rel["apps/ios/Sources/Features/Editor/Edit.swift"].imports)
            self.assertIn("src/core", by_rel["src/app/main.rs"].imports)
            self.assertEqual(by_rel["src/app/main.rs"].test_funcs, 1)


if __name__ == "__main__":
    unittest.main()
