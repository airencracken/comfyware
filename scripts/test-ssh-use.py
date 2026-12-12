#!/usr/bin/env python3
"""Verify the SSH USE flag on the current terminal-enabled recipes."""

import json
from pathlib import Path
import subprocess
import textwrap
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
APPS = ("overlook", "tidings", "witmoot")
RELEASES = json.loads((ROOT / "release-catalog.json").read_text())["releases"]
RECORD_PHASES = r'''
inherit() { :; }
use() { [[ $1 == ssh && $ENABLE_SSH == 1 ]]; }
ego() { printf '%s\0' "$@"; }
makeinfo() { printf '%s\0' makeinfo "$@"; }
PN=$2
PV=$3
P="${PN}-${PV}"
FILESDIR="${1%/*}/files"
T=/test-temp
ENABLE_SSH=$4
source "$1" || exit 1
printf '%s\0' "$IUSE" "${PATCHES[@]}" compile-phase
src_compile || exit 1
src_test || exit 1
'''


class SSHUseTests(unittest.TestCase):
    def test_use_flag_selects_both_compile_and_test_tags(self):
        for app in APPS:
            package = ROOT / "www-apps" / app
            name = f"{app}-{RELEASES[app]}"
            for recipe in (package / f"{name}.ebuild", package / f"{app}-9999.ebuild"):
                if not recipe.exists() and app == "overlook" and recipe.stem.endswith("-9999"):
                    continue
                for enabled in (False, True):
                    with self.subTest(recipe=recipe.name, enabled=enabled):
                        output = subprocess.check_output([
                            "bash", "-c", RECORD_PHASES, "ssh-use-test", str(recipe), app, RELEASES[app],
                            str(int(enabled)),
                        ]).decode().rstrip("\0").split("\0")
                        flags, *original = output
                        self.assertIn("+ssh", flags.split())
                        start = original.index("compile-phase")
                        patches, original = original[:start], original[start + 1:]
                        patch = package / "files" / f"{name}-ssh-tests.patch"
                        expected = [str(patch)] if recipe.stem == name and patch.is_file() else []
                        self.assertEqual(patches, expected)
                        self.assertIn("makeinfo", original)
                        doc_index = original.index("makeinfo")
                        test_index = original.index("test")
                        for phase, action in ((original[:doc_index], "build"), (original[test_index:], "test")):
                            self.assertEqual(phase[0], action)
                            self.assertEqual(phase.count("-tags=no_ssh"), 0 if enabled else 1)
                        self.assertIn(f"./cmd/{app}", original[:doc_index])
                        self.assertEqual(original[doc_index:test_index], [
                            "makeinfo", "--no-split", "-o", f"/test-temp/{app}.info", f"docs/{app}.texi",
                        ])
                        self.assertIn("./...", original[test_index:])

    def test_ssh_test_backports_touch_only_tests_and_mutation_tables(self):
        for app, version in (("overlook", "0.9.0"), ("tidings", "0.23.0"), ("witmoot", "0.32.0")):
            package = ROOT / "www-apps" / app
            patch = package / "files" / f"{app}-{version}-ssh-tests.patch"
            recipe = package / f"{app}-{version}.ebuild"
            self.assertIn('"${FILESDIR}/${P}-ssh-tests.patch"', recipe.read_text())
            stats = subprocess.check_output(["git", "apply", "--numstat", str(patch)], cwd=ROOT, text=True)
            paths = {line.split("\t")[-1] for line in stats.splitlines()}
            self.assertTrue(any(path.endswith("_test.go") for path in paths))
            for path in paths:
                self.assertRegex(path, r"^(internal/\w+/\w+_test\.go|scripts/mutations(/join)?\.json)$")

    def test_ssh_flag_and_manuals_are_registered(self):
        for app in APPS:
            with self.subTest(package=app):
                package = ROOT / "www-apps" / app
                metadata = ET.parse(package / "metadata.xml")
                self.assertIsNotNone(metadata.find("./use/flag[@name='ssh']"))
                recipe = (package / f"{app}-{RELEASES[app]}.ebuild").read_text()
                self.assertIn("sys-apps/texinfo", recipe)
                self.assertIn('doman "docs/${PN}.1"', recipe)
                self.assertIn('doinfo "${T}/${PN}.info"', recipe)

    def test_ci_uses_current_archive_for_live_recipes(self):
        workflow = (ROOT / ".github/workflows/qa.yml").read_text()
        phase = textwrap.dedent(workflow.split("      - name: Check service and logging installation\n")[1].split("        run: |\n")[1])
        stub = r"""
curl() { :; }
tar() { :; }
python3() {
    if [[ $1 != scripts/verify-distfile.py ]]; then
        command python3 "$@"
    fi
}
bash() {
    if [[ $2 == *-9999.ebuild ]]; then
        app=$(basename "$2" -9999.ebuild) || return 1
        current=$(python3 -c 'import json,sys; print(json.load(open("release-catalog.json"))["releases"][sys.argv[1]])' "$app") || return 1
        case "$3" in
            */"$app-$current.ebuild"|*/"$app-$current"-r[0-9]*.ebuild) ;;
            *) printf 'Live recipe received the wrong source: %s\n' "$3" >&2; return 1 ;;
        esac
    fi
}
"""
        subprocess.run(["bash", "-c", stub + phase], cwd=ROOT, check=True)


if __name__ == "__main__":
    unittest.main()
