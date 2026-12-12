#!/usr/bin/env python3
"""Require source builds to use a Go release with the HTTP server fix."""

from pathlib import Path
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


def minimum_go_version(text):
    text = "\n".join(line.split("#", 1)[0] for line in text.splitlines())
    dependencies = re.findall(r'^BDEPEND\+?="([^"]*)"', text, re.MULTILINE)
    versions = re.findall(r'(?<!\S)>=dev-lang/go-(\d+)\.(\d+)(?:\.(\d+))?(?=\s|$)',
                          "\n".join(dependencies))
    return max((tuple(int(n or 0) for n in version) for version in versions), default=(0, 0, 0))


def validate_toolchain(text):
    if minimum_go_version(text) < (1, 26, 11):
        raise ValueError("source builds require Go 1.26.11 or a newer patched release")


# Go 1.26.12 fixes GO-2026-7037, -7038, -7039, -7049, -7051 and -7052, which
# the December 2026 releases name as their minimum for source builds.
CURRENT_MINIMUM = (1, 26, 12)
CURRENT_APPS = ("imvault", "witmoot", "songstead", "folkweave", "tidings", "overlook")


def validate_current_toolchain(text):
    if minimum_go_version(text) < CURRENT_MINIMUM:
        raise ValueError("current releases require Go 1.26.12 or a newer patched release")


def current_recipes():
    """Yield the catalog's release recipe and any live recipe for each app."""
    releases = json.loads((ROOT / "release-catalog.json").read_text())["releases"]
    for app in CURRENT_APPS:
        package = ROOT / "www-apps" / app
        yield package / f"{app}-{releases[app]}.ebuild"
        if (package / f"{app}-9999.ebuild").exists():
            yield package / f"{app}-9999.ebuild"


def validate_oidc_license(text):
    match = re.search(r'^LICENSE="([^"\n]+)"', text, re.M)
    if match is None or 'Apache-2.0' not in match[1].split():
        raise ValueError('the OIDC verifier dependencies require Apache-2.0')


class ToolchainTests(unittest.TestCase):
    def test_all_live_and_release_recipes_require_the_patched_toolchain(self):
        recipes = sorted((ROOT / "www-apps").glob("*/*.ebuild"))
        self.assertTrue(recipes)
        for recipe in recipes:
            with self.subTest(recipe=recipe.name):
                validate_toolchain(recipe.read_text())

    def test_removed_weakened_or_commented_dependencies_are_rejected(self):
        for dependency in ("", "dev-lang/go", ">=dev-lang/go-1.26", ">=dev-lang/go-1.26.0",
                           ">=dev-lang/go-1.26.10", ">=dev-lang/go-1.25.99",
                           "# >=dev-lang/go-1.26.11"):
            with self.subTest(dependency=dependency):
                with self.assertRaises(ValueError):
                    validate_toolchain('BDEPEND="\n' + dependency + '\n"')
        with self.assertRaises(ValueError):
            validate_toolchain('# BDEPEND="\n>=dev-lang/go-1.26.11\n"')

    def test_current_and_live_recipes_require_the_december_toolchain(self):
        recipes = list(current_recipes())
        self.assertEqual(len(recipes), 11)
        for recipe in recipes:
            with self.subTest(recipe=recipe.name):
                self.assertTrue(recipe.exists(), f"{recipe.name} is missing")
                validate_current_toolchain(recipe.read_text())

    def test_older_or_commented_current_toolchains_are_rejected(self):
        for dependency in ("", "dev-lang/go", ">=dev-lang/go-1.26.11", ">=dev-lang/go-1.26",
                           ">=dev-lang/go-1.25.99", "# >=dev-lang/go-1.26.12",
                           "<dev-lang/go-1.26.12", ">=dev-lang/go-1.26.120x"):
            with self.subTest(dependency=dependency):
                with self.assertRaises(ValueError):
                    validate_current_toolchain('BDEPEND+="\n' + dependency + '\n"')
        for dependency in (">=dev-lang/go-1.26.12", ">=dev-lang/go-1.27.5"):
            validate_current_toolchain('BDEPEND+="\n' + dependency + '\n"')

    def test_suite_releases_and_live_recipes_cover_oidc_dependency_licenses(self):
        versions = {'folkweave': '0.5.0', 'imvault': '0.24.0', 'songstead': '0.15.0',
                    'tidings': '0.7.0', 'witmoot': '0.22.0'}
        for app, version in versions.items():
            for release in (version, '9999'):
                recipe = ROOT / 'www-apps' / app / f'{app}-{release}.ebuild'
                text = recipe.read_text()
                with self.subTest(recipe=recipe.name):
                    validate_oidc_license(text)
                    validate_toolchain(text)

    def test_missing_commented_and_near_match_oidc_licenses_are_rejected(self):
        original = 'LICENSE="AGPL-3+ Apache-2.0 BSD MIT"'
        validate_oidc_license(original)
        for text in ('', original.replace('Apache-2.0', ''), '# ' + original,
                     original.replace('Apache-2.0', 'Apache-2'),
                     original.replace('Apache-2.0', 'Apache-2.0-or-later')):
            with self.subTest(text=text), self.assertRaises(ValueError):
                validate_oidc_license(text)

    def test_supported_patch_releases(self):
        for version in ("1.26.11", "1.26.12", "1.27.4"):
            validate_toolchain('BDEPEND+="\n>=dev-lang/go-' + version + '\n"')

    def test_comfysso_go_dependency_matches_documented_keyword(self):
        recipes = sorted((ROOT / "www-apps" / "comfysso").glob("*.ebuild"))
        self.assertTrue(recipes)
        readme = (ROOT / "README.md").read_text()
        current = json.loads((ROOT / "release-catalog.json").read_text())["releases"]["comfysso"]
        self.assertIn(ROOT / "www-apps/comfysso" / f"comfysso-{current}.ebuild", recipes)
        for recipe in recipes:
            with self.subTest(recipe=recipe.name):
                minimum = minimum_go_version(recipe.read_text())
                self.assertGreaterEqual(minimum, (1, 27, 4))
                if recipe.stem != f"comfysso-{current}":
                    continue
                self.assertGreaterEqual(minimum, (1, 27, 5))
                version = ".".join(map(str, minimum))
                self.assertIn(f"=dev-lang/go-{version} ~amd64", readme.splitlines())


if __name__ == "__main__":
    unittest.main()
