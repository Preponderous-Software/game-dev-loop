"""Tests for bin/gdl: the parts that need no network (git runs on a throwaway repo)."""

import contextlib
import importlib.machinery
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GDL_PATH = os.path.join(os.path.dirname(HERE), "bin", "gdl")
_loader = importlib.machinery.SourceFileLoader("gdl", GDL_PATH)
_spec = importlib.util.spec_from_loader("gdl", _loader)
gdl = importlib.util.module_from_spec(_spec)
_loader.exec_module(gdl)

CONFIG = """
[game]
name = Demo
repo = Example-Org/demo
base = main
skill_repo = Example-Org/demo-dev-loop
dir_env = GDL_TEST_DEMO_DIR

[checks]
required =
    Build
    Tests (Linux)

[anchor]
ok = echo "3 checks, 0 failed"
quiet = true
bad = echo nope

[anchor.expect]
ok = (\\d+) checks, 0 failed
bad = all good

[pins]
fingerprint = src/sim.h|kFingerprint\\s*=\\s*(0x[0-9a-f]+)
golden = tests/golden/**

[hazards]
libm = src/sim/**|std::sin\\(

[dnam]
paths = LICENSE
diff_patterns =
    DEMO_STRATA_REF

[docs]
files = README.md

[version]
sources =
    CMakeLists.txt:project\\(demo VERSION ([0-9.]+)
    version.txt:^v?([0-9][^\\s]*)
"""


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@e", *args], cwd=cwd, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def call(game, fn, args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = fn(game, args)
    return code, out.getvalue()


class GameRepoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "demo")
        os.makedirs(self.root)
        cfg = os.path.join(self.tmp.name, "demo.ini")
        with open(cfg, "w") as f:
            f.write(CONFIG)
        os.environ["GDL_TEST_DEMO_DIR"] = self.root
        self.game = gdl.Game(cfg)
        git(self.root, "init", "-q")
        git(self.root, "checkout", "-q", "-b", "main")
        write(self.root, "src/sim.h", "constexpr auto kFingerprint = 0xabc;\n")
        write(self.root, "src/sim/rules.cpp", "int f() { return 1; }\n")
        write(self.root, "LICENSE", "MIT\n")
        write(self.root, "CMakeLists.txt", "project(demo VERSION 1.2.0)\nset(DEMO_STRATA_REF abc)\n")
        write(self.root, "version.txt", "1.2.0-SNAPSHOT\n")
        write(self.root, "README.md", "![shot](docs/a.png) [arch](ARCH.md) [web](https://x.y) [here](#top)\n")
        write(self.root, "docs/a.png", "png")
        write(self.root, "ARCH.md", "# arch\n")
        write(self.root, "big.txt", "".join("line %d\n" % i for i in range(80)))
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")
        git(self.root, "branch", "base")
        git(self.root, "checkout", "-q", "-b", "work")

    def tearDown(self):
        os.environ.pop("GDL_TEST_DEMO_DIR", None)
        self.tmp.cleanup()

    def commit(self):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "change")

    def test_clean_branch_passes_every_local_check(self):
        write(self.root, "src/other.cpp", "int g() { return 2; }\n")
        self.commit()
        for fn in (gdl.cmd_hazards, gdl.cmd_pins, gdl.cmd_dnam):
            code, out = call(self.game, fn, ["--base", "base"])
            self.assertEqual(code, 0, out)
        self.assertEqual(call(self.game, gdl.cmd_docs, [])[0], 0)
        self.assertEqual(call(self.game, gdl.cmd_version, [])[0], 0)

    def test_hazard_only_under_its_glob(self):
        write(self.root, "src/sim/rules.cpp", "double f(double x) { return std::sin(x); }\n")
        write(self.root, "src/view.cpp", "double g(double x) { return std::sin(x); }\n")
        self.commit()
        code, out = call(self.game, gdl.cmd_hazards, ["--base", "base"])
        self.assertEqual(code, 1)
        self.assertIn("src/sim/rules.cpp", out)
        self.assertNotIn("src/view.cpp", out)

    def test_pins_report_value_and_glob_moves(self):
        write(self.root, "src/sim.h", "constexpr auto kFingerprint = 0xdef;\n")
        write(self.root, "tests/golden/a.txt", "new\n")
        self.commit()
        code, out = call(self.game, gdl.cmd_pins, ["--base", "base"])
        self.assertEqual(code, 1)
        self.assertIn("MOVED fingerprint: 0xabc -> 0xdef", out)
        self.assertIn("MOVED golden: tests/golden/a.txt", out)

    def test_dnam_paths_patterns_and_big_deletions(self):
        write(self.root, "LICENSE", "Apache\n")
        write(self.root, "CMakeLists.txt", "project(demo VERSION 1.2.0)\nset(DEMO_STRATA_REF def)\n")
        write(self.root, "big.txt", "")
        write(self.root, ".github/workflows/ci.yml", "on: push\n")
        self.commit()
        code, out = call(self.game, gdl.cmd_dnam, ["--base", "base"])
        self.assertEqual(code, 1)
        self.assertIn("path LICENSE", out)
        self.assertIn(".github/workflows/ci.yml", out)
        self.assertIn("big.txt deletes 80 lines", out)
        self.assertIn("DEMO_STRATA_REF", out)

    def test_docs_find_broken_links_and_skip_urls_and_code(self):
        write(self.root, "README.md", "[gone](missing.md) [web](https://x.y)\n```\n[code](nope.md)\n```\n")
        code, out = call(self.game, gdl.cmd_docs, [])
        self.assertEqual(code, 1)
        self.assertIn("missing.md", out)
        self.assertNotIn("nope.md", out)

    def test_version_disagreement(self):
        write(self.root, "version.txt", "1.3.0\n")
        code, out = call(self.game, gdl.cmd_version, [])
        self.assertEqual(code, 1)
        self.assertIn("disagree", out)

    def test_anchor_checks_exit_output_and_silence(self):
        code, out = call(self.game, gdl.cmd_anchor, ["ok"])
        self.assertEqual(code, 0, out)
        self.assertIn("PASS ok: 3 checks, 0 failed", out)
        code, out = call(self.game, gdl.cmd_anchor, ["quiet"])
        self.assertEqual(code, 1)
        self.assertIn("printed nothing", out)
        code, out = call(self.game, gdl.cmd_anchor, ["bad"])
        self.assertEqual(code, 1)
        self.assertIn("output lacks /all good/", out)


class PureTest(unittest.TestCase):
    def test_gate_needs_every_bucket_green_and_required_checks_passed(self):
        req = ["Build", "Tests (Linux)"]
        ok = [{"name": "Build", "bucket": "pass"}, {"name": "Tests (Linux)", "bucket": "pass"},
              {"name": "Release", "bucket": "skipping"}]
        self.assertEqual(gdl.evaluate_checks(ok, req)["verdict"], "PASS")
        pending = ok + [{"name": "Web", "bucket": "pending"}]
        self.assertEqual(gdl.evaluate_checks(pending, req)["verdict"], "FAIL")
        skipped_required = [{"name": "Build", "bucket": "pass"}, {"name": "Tests (Linux)", "bucket": "skipping"}]
        r = gdl.evaluate_checks(skipped_required, req)
        self.assertEqual(r["required_not_passed"], ["Tests (Linux)"])
        self.assertEqual(gdl.evaluate_checks([{"name": "Build", "bucket": "pass"}], req)["required_missing"],
                         ["Tests (Linux)"])
        self.assertEqual(gdl.evaluate_checks([], [])["verdict"], "FAIL")

    def test_signoff(self):
        good = "Summary\n\nThe tests were run.\n\n---\n\n_drafted by Claude on behalf of Daniel Stephenson_\n"
        self.assertEqual(gdl.signoff_problems(good), [])
        self.assertTrue(gdl.signoff_problems("The tests were run.\n"))
        first = "I ran the tests.\n```\nI am code\n```\n---\n_drafted by Claude on behalf of Daniel Stephenson_\n"
        problems = gdl.signoff_problems(first)
        self.assertEqual(len(problems), 1)
        self.assertIn("line 1", problems[0])

    def test_repo_mentions(self):
        text = ("See Preponderous-Software/strata, https://github.com/Other-Org/thing.git and "
                "Linux/MSVC or src/sim/rules.")
        found = gdl.repo_mentions(text, gdl.DEFAULT_OWNERS)
        self.assertEqual(found, ["Other-Org/thing", "Preponderous-Software/strata"])

    def test_version_normalisation(self):
        self.assertEqual(gdl.normalise_version("v0.5.1-SNAPSHOT"), "0.5.1")
        self.assertEqual(gdl.normalise_version("0.2.1.dev0"), "0.2.1")

    def test_bundled_configs_validate(self):
        for path in gdl.bundled_configs():
            self.assertEqual(gdl.validate_game(gdl.Game(path)), [], path)


if __name__ == "__main__":
    unittest.main()
