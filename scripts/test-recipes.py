#!/usr/bin/env python3
"""Check recipe conventions, release/live parity, and the staged install check."""

from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
APPS = ("imvault", "witmoot", "songstead")
VERSION = re.compile(r"^(\d+\.\d+\.\d+)(-r\d+)?$")


def release_recipes(app):
    """Return the release recipes for an app, oldest first."""
    found = []
    for recipe in (ROOT / "www-apps" / app).glob(f"{app}-*.ebuild"):
        version = recipe.stem.removeprefix(app + "-")
        if version == "9999":
            continue
        match = VERSION.fullmatch(version)
        if not match:
            raise ValueError(f"{recipe.name}: unexpected version {version!r}")
        upstream = tuple(int(part) for part in match[1].split("."))
        revision = int(match[2][2:]) if match[2] else 0
        found.append((upstream, revision, recipe))
    return [recipe for _, _, recipe in sorted(found)]


def recipe_errors(text):
    """Return the convention violations in one recipe's text."""
    errors = []
    compile_phase = re.search(r"^src_compile\(\) \{\n(.*?)^\}", text, re.MULTILINE | re.DOTALL)
    if not compile_phase:
        errors.append("missing src_compile")
    else:
        body = compile_phase[1]
        if re.search(r"-ldflags=[\"']?[^\n]*-[sw]\b", body):
            errors.append("binary is stripped before Portage can split debug information")
        if "CGO_ENABLED=0" not in body:
            errors.append("build does not disable cgo")
        if "-buildvcs=false" in body:
            errors.append("-buildvcs=false duplicates the eclass GOFLAGS")
    if 'docompress -x "/usr/share/doc/${PF}/examples"' not in text:
        errors.append("proxy examples would be compressed")
    if re.search(r"^DOCS=\([^)]*\bLICENSE\b", text, re.MULTILINE):
        errors.append("license texts belong in LICENSE, not DOCS")
    if re.search(r'^KEYWORDS=""', text, re.MULTILINE):
        errors.append("empty KEYWORDS is redundant")
    return errors


def live_equivalent(release_text, app):
    """Translate a release recipe into the live recipe it should match."""
    text = release_text.replace(
        "# SPDX-License-Identifier: AGPL-3.0-or-later\n",
        "# SPDX-License-Identifier: AGPL-3.0-or-later\n# Live ebuild for the master branch.\n", 1)
    text = re.sub(r"^(?:# Backport[^\n]*\n)?PATCHES=\([^)]*\)\n\n", "", text, flags=re.MULTILINE)
    text = text.replace("inherit go-module systemd", "inherit git-r3 go-module systemd", 1)
    text = re.sub(r'SRC_URI="\n.*?"\nS="\$\{WORKDIR\}/\$\{PN\}_\$\{PV\}_source"\n',
                  f'EGIT_REPO_URI="https://github.com/airencracken/{app}.git"\nEGIT_BRANCH="master"\n',
                  text, count=1, flags=re.DOTALL)
    text = text.replace('KEYWORDS="~amd64 ~arm64"\n',
                        '# go-module_live_vendor refuses to run without this.\nPROPERTIES="live"\n', 1)
    text = text.replace(
        "src_configure() {",
        "src_unpack() {\n\tgit-r3_src_unpack\n"
        "\t# Vendor the modules from go.mod so the build itself needs no network.\n"
        "\tgo-module_live_vendor\n}\n\nsrc_configure() {", 1)
    text = text.replace("/releases/tag/v${PV}", "/commits/master")
    return text.replace("/tree/v${PV}/docs", "/tree/master/docs")


def compile_arguments(recipe, app, version):
    """Execute the compile phase with a recording Go helper."""
    script = r"""
inherit() { :; }
ego() { printf '%s\0' "$@"; }
makeinfo() { :; }
use() { [[ $1 == ssh ]]; }
PN=$2
PV=$3
source "$1" || exit 1
src_compile || exit 1
"""
    result = subprocess.run(["bash", "-c", script, "compile-test", str(recipe), app, version],
                            check=True, capture_output=True)
    return result.stdout.decode().rstrip("\0").split("\0")


def validate_compiled_version(arguments, version):
    if arguments.count("-ldflags") != 1:
        raise ValueError("compile must stamp one version")
    if arguments[arguments.index("-ldflags") + 1] != "-X main.version=" + version:
        raise ValueError("compile stamped the wrong version")


class CompiledVersionTests(unittest.TestCase):
    def test_release_and_live_builds_report_the_package_version(self):
        for app in APPS:
            release = release_recipes(app)[-1]
            upstream = release.stem.removeprefix(app + "-").split("-r", 1)[0]
            for recipe, version in [(release, upstream),
                                    (release.parent / f"{app}-9999.ebuild", "9999")]:
                with self.subTest(recipe=recipe.name):
                    arguments = compile_arguments(recipe, app, version)
                    validate_compiled_version(arguments, version)
                    self.assertEqual(arguments[0], "build")
                    self.assertEqual(arguments[-1], f"./cmd/{app}")

    def test_missing_or_wrong_version_is_rejected(self):
        recipe = release_recipes("imvault")[-1]
        for text in [recipe.read_text().replace(' -ldflags "-X main.version=${PV}"', ''),
                     recipe.read_text().replace('-X main.version=${PV}', '-X main.version=old')]:
            with tempfile.TemporaryDirectory() as directory:
                broken = Path(directory) / "imvault.ebuild"
                broken.write_text(text)
                with self.assertRaises(ValueError):
                    validate_compiled_version(compile_arguments(broken, "imvault", "0.13.1"), "0.13.1")


class RecipeConventions(unittest.TestCase):
    def test_every_recipe_follows_conventions(self):
        for app in APPS:
            for recipe in (ROOT / "www-apps" / app).glob("*.ebuild"):
                with self.subTest(recipe=recipe.name):
                    self.assertEqual(recipe_errors(recipe.read_text()), [])

    def test_live_recipe_matches_newest_release(self):
        for app in APPS:
            with self.subTest(app=app):
                newest = release_recipes(app)[-1]
                live = ROOT / "www-apps" / app / f"{app}-9999.ebuild"
                self.assertEqual(live.read_text(), live_equivalent(newest.read_text(), app),
                                 f"{live.name} drifted from {newest.name}")

    def test_witmoot_revision_applies_reading_progress_to_the_same_distfiles(self):
        package = ROOT / "www-apps/witmoot"
        script = r'''
inherit() { :; }
PN=witmoot
PV=0.26.2
P="${PN}-${PV}"
PF="$2"
FILESDIR="$3"
source "$1" || exit 1
printf '%s\0' "$SRC_URI" "${PATCHES[@]}"
'''
        values = {}
        for version in ("witmoot-0.26.2", "witmoot-0.26.2-r1"):
            result = subprocess.run(["bash", "-c", script, "reading-progress-test",
                                     str(package / (version + ".ebuild")), version, str(package / "files")],
                                    check=True, capture_output=True, text=True)
            values[version] = result.stdout.rstrip("\0").split("\0")
        patch = package / "files/witmoot-0.26.2-r1-reading-progress.patch"
        self.assertEqual(values["witmoot-0.26.2-r1"], [*values["witmoot-0.26.2"], str(patch)])
        paths = subprocess.check_output(["git", "apply", "--numstat", patch], text=True, cwd=ROOT)
        for path in ("internal/forum/migrations/025_reading_progress.sql",
                     "internal/forum/templates/conversations.html", "internal/forum/reading_progress_test.go"):
            self.assertIn(path, paths)

    def test_convention_mutations_are_rejected(self):
        text = release_recipes("witmoot")[-1].read_text()
        mutations = {
            "binary is stripped": text.replace("ego build -trimpath",
                                               'ego build -trimpath -ldflags="-s -w"'),
            "does not disable cgo": text.replace("CGO_ENABLED=0 ego", "ego"),
            "duplicates the eclass": text.replace("-trimpath", "-buildvcs=false -trimpath"),
            "would be compressed": text.replace('docompress -x "/usr/share/doc/${PF}/examples"', ""),
            "license texts": text.replace("DOCS=( README.md", "DOCS=( LICENSE README.md"),
            "empty KEYWORDS": text + 'KEYWORDS=""\n',
        }
        for expected, mutated in mutations.items():
            with self.subTest(mutation=expected):
                self.assertNotEqual(mutated, text, "mutation did not apply")
                self.assertTrue(any(expected in error for error in recipe_errors(mutated)))

    def test_parity_detects_drift(self):
        text = release_recipes("imvault")[-1].read_text()
        live = live_equivalent(text, "imvault")
        self.assertNotEqual(live_equivalent(text.replace("fperms 0600", "fperms 0644"), "imvault"), live)

    def test_release_preparation_accepts_archives_and_rejects_changed_pins(self):
        for app, version in (("imvault", "0.28.0"), ("imvault", "0.28.2"), ("witmoot", "0.25.1")):
            with self.subTest(app=app, version=version):
                self.check_release_preparation(app, version)

    def check_release_preparation(self, app, version):
        package = ROOT / "www-apps" / app
        self.assertIn('PATCHES=( "${FILESDIR}/${P}-archive-prepare.patch" )',
                      (package / f"{app}-{version}.ebuild").read_text())
        patch = package / "files" / f"{app}-{version}-archive-prepare.patch"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "scripts" / "release" / "prepare.sh"
            script.parent.mkdir(parents=True)
            script.write_text(
                '#!/bin/sh\n# SPDX-License-Identifier: AGPL-3.0-or-later\n'
                'cd "$(dirname "$0")/../.." || exit 1\nexport GOWORK=off\n'
                'go mod download || exit 1\ngo mod verify || exit 1\n'
                'git diff --exit-code -- go.mod go.sum || exit 1\n'
                'exec python3 scripts/comfy.py prepare-release "$@"\n')
            (root / "scripts" / "comfy.py").write_text(
                "from pathlib import Path\nPath('prepared').touch()\n")
            (root / "go.mod").write_text(f"module {app}\n")
            (root / "go.sum").write_text("original checksum\n")
            go = root / "go"
            go.write_text('#!/bin/sh\nif [ "$2" = download ] && [ "$CHANGE_PIN" = yes ]; then\n'
                          '    printf "modified checksum\\n" > go.sum || exit 1\nfi\nexit 0\n')
            go.chmod(0o755)
            subprocess.run(["patch", "--batch", "-p1", "-i", patch],
                           cwd=root, check=True, capture_output=True)
            env = dict(os.environ, PATH=f"{root}:{os.environ['PATH']}",
                       GIT_CEILING_DIRECTORIES=str(root.parent))
            subprocess.run(["sh", script], cwd=root, env=dict(env, CHANGE_PIN="no"),
                           check=True, capture_output=True)
            result = root / "prepared"
            self.assertTrue(result.exists())
            result.unlink()
            changed = subprocess.run(["sh", script], cwd=root, env=dict(env, CHANGE_PIN="yes"),
                                     capture_output=True)
            self.assertNotEqual(changed.returncode, 0)
            self.assertFalse(result.exists())
            pins = root / "go.sum"
            pins.write_text("original checksum\n")
            subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "add", "go.mod", "go.sum"], cwd=root, check=True, capture_output=True)
            pins.write_text("uncommitted checksum\n")
            dirty = subprocess.run(["sh", script], cwd=root, env=dict(env, CHANGE_PIN="no"),
                                   capture_output=True)
            self.assertNotEqual(dirty.returncode, 0)
            self.assertFalse(result.exists())


ALL_APPS = ("imvault", "witmoot", "songstead", "folkweave", "tidings")


def description_errors(text):
    """Return DESCRIPTION problems, following the Gentoo devmanual's wording rules."""
    match = re.search(r'^DESCRIPTION="([^"]*)"$', text, re.MULTILINE)
    if not match:
        return ["missing DESCRIPTION"]
    description = match[1]
    errors = []
    if re.match(r"(?i)(a|an|the)\b", description):
        errors.append("DESCRIPTION starts with an article")
    if not description[:1].isupper():
        errors.append("DESCRIPTION does not start with a capital letter")
    if description.endswith("."):
        errors.append("DESCRIPTION ends with a full stop")
    if len(description) > 80:
        errors.append("DESCRIPTION is longer than 80 characters")
    if not description.startswith("Self-hosted "):
        errors.append("DESCRIPTION does not follow the family wording")
    return errors


def current_recipes():
    """Return each app's newest release recipe and its live recipe."""
    found = []
    for app in ALL_APPS:
        found.append(release_recipes(app)[-1])
        found.append(ROOT / "www-apps" / app / f"{app}-9999.ebuild")
    return found


class DescriptionConventions(unittest.TestCase):
    def test_current_descriptions_are_consistent(self):
        for recipe in current_recipes():
            with self.subTest(recipe=recipe.name):
                self.assertEqual(description_errors(recipe.read_text()), [])

    def test_description_mutations_are_rejected(self):
        text = release_recipes("witmoot")[-1].read_text()
        original = re.search(r'^DESCRIPTION="([^"]*)"$', text, re.MULTILINE)[1]
        mutations = {
            "article": "A " + original[0].lower() + original[1:],
            "capital": original[0].lower() + original[1:],
            "full stop": original + ".",
            "80 characters": original + " " + "x" * 80,
            "family wording": "Bulletin board for friends and family",
        }
        for expected, description in mutations.items():
            with self.subTest(mutation=expected):
                mutated = text.replace(f'DESCRIPTION="{original}"', f'DESCRIPTION="{description}"')
                self.assertNotEqual(mutated, text, "mutation did not apply")
                self.assertTrue(any(expected in error for error in description_errors(mutated)))
        self.assertEqual(description_errors(text.replace(f'DESCRIPTION="{original}"\n', "")), ["missing DESCRIPTION"])
        for article in ("An", "The"):
            mutated = text.replace(f'DESCRIPTION="{original}"', f'DESCRIPTION="{article} {original}"')
            self.assertIn("DESCRIPTION starts with an article", description_errors(mutated))


def postinst_messages(text, replacing="", flags=()):
    """Run a recipe's pkg_postinst and return the lines it logs."""
    function = re.search(r"^pkg_postinst\(\) \{\n.*?^\}\n", text, re.MULTILINE | re.DOTALL)
    if not function:
        raise AssertionError("the recipe has no pkg_postinst")
    script = "\n".join([
        "elog() { printf '%s\\n' \"$*\"; }",
        "ewarn() { printf '%s\\n' \"$*\"; }",
        "einfo() { printf '%s\\n' \"$*\"; }",
        'use() { case " $USE_FLAGS " in *" $1 "*) return 0 ;; esac; return 1; }',
        "PV=1.2.3 PF=app-1.2.3",
        f"REPLACING_VERSIONS='{replacing}'",
        f"USE_FLAGS='{' '.join(flags)}'",
        function[0],
        "pkg_postinst || exit 1",
    ])
    result = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        raise AssertionError(result.stderr or "pkg_postinst failed")
    return result.stdout.splitlines()


def postinst_errors(text, app):
    """Return problems with the first-install and upgrade messages."""
    errors = []
    first = postinst_messages(text)
    full = postinst_messages(text, flags=("bubblewrap",))
    upgrade = postinst_messages(text, replacing="1.2.2", flags=("bubblewrap",))
    if len(full) > 14:
        errors.append(f"first-install message has {len(full)} lines, more than 14")
    for phrase in (f"{app} setup", f"{app} create-owner", f"{app} set-password",
                   f"/etc/conf.d/{app}", "off-host", "docs/automatic-backups.md"):
        if not any(phrase in line for line in first):
            errors.append(f"first-install message does not mention {phrase}")
    if len(upgrade) != 1 or f"github.com/airencracken/{app}/" not in upgrade[0]:
        errors.append("upgrade message is not one line pointing at the changes")
    if any(len(line) > 100 for line in full):
        errors.append("message line longer than 100 characters")
    return errors


class InstallMessages(unittest.TestCase):
    def test_current_messages_are_concise(self):
        for recipe in current_recipes():
            app = recipe.parent.name
            with self.subTest(recipe=recipe.name):
                self.assertEqual(postinst_errors(recipe.read_text(), app), [])

    def test_upgrades_point_at_the_matching_changes(self):
        for recipe in current_recipes():
            app = recipe.parent.name
            want = "/commits/master" if recipe.name.endswith("-9999.ebuild") else "/releases/tag/v1.2.3"
            with self.subTest(recipe=recipe.name):
                self.assertTrue(postinst_messages(recipe.read_text(), replacing="1.2.2")[0].endswith(app + want))

    def test_imvault_separates_built_in_and_optional_backups(self):
        text = "\n".join(postinst_messages(release_recipes("imvault")[-1].read_text()))
        self.assertIn("Automatic backups are built in", text)
        self.assertIn("Neither is enabled", text)
        self.assertLess(text.index("built in"), text.index("imvault-backup.timer"))

    def test_bubblewrap_note_follows_the_use_flag(self):
        text = release_recipes("witmoot")[-1].read_text()
        self.assertFalse(any("Bubblewrap" in line for line in postinst_messages(text)))
        self.assertTrue(any("Bubblewrap" in line for line in postinst_messages(text, flags=("bubblewrap",))))

    def test_message_mutations_are_rejected(self):
        text = release_recipes("songstead")[-1].read_text()
        mutations = {
            "upgrade message": text.replace("\t\treturn\n", "", 1),
            "more than 14": text.replace('\telog "Guides:', '\telog "x"\n' * 10 + '\telog "Guides:', 1),
            "off-host": text.replace("off-host", "elsewhere"),
            "longer than 100": text.replace("Command-line owner:", "Command-line owner:" + " " * 100),
        }
        for expected, mutated in mutations.items():
            with self.subTest(mutation=expected):
                self.assertNotEqual(mutated, text, "mutation did not apply")
                self.assertTrue(any(expected in error for error in postinst_errors(mutated, "songstead")))
        with self.assertRaises(AssertionError):
            postinst_messages(text.replace("pkg_postinst() {", "pkg_other() {"))
        hostile = postinst_messages(text, replacing="$(touch /nonexistent/x); 1.0")
        self.assertEqual(len(hostile), 1)


def readme_errors(readme, newest):
    """Return README claims that disagree with the newest release recipes."""
    errors = []
    for app, version in newest.items():
        if f"| `www-apps/{app}` | `{version}` |" not in readme:
            errors.append(f"package table does not list {app} {version}")
        for pinned in re.findall(rf"github\.com/airencracken/{app}/blob/v([0-9.]+)/", readme):
            if pinned != version:
                errors.append(f"{app} link pinned to v{pinned}, not v{version}")
    if re.search(r"\bimvault\b", prose(readme)):
        errors.append("Imvault is capitalised in prose")
    return errors


# The family's canonical order, as the website lists the apps.
CANONICAL_APPS = ("imvault", "witmoot", "songstead", "folkweave", "tidings", "overlook", "comfysso")
# User steps first, maintainer tooling and side projects last.
README_ORDER = ("Add the overlay", "Install", "Update", "Maintain", "Coordinated releases", "Also made here")


def readme_structure_errors(readme):
    """Return README layout problems: section order and package table order."""
    errors = []
    headings = re.findall(r"^## (.+)$", readme, re.MULTILINE)
    present = [heading for heading in headings if heading in README_ORDER]
    if present != list(README_ORDER):
        errors.append("README sections are out of order: " + ", ".join(present))
    elif headings[-1] != README_ORDER[-1]:
        errors.append("README sections are out of order: Also made here must come last")
    # Release-by-release notes belong in RELEASE-HISTORY.md, not the install guide.
    names = "|".join(name.capitalize() for name in CANONICAL_APPS)
    for note in re.findall(rf"\b(?:{names}) [0-9]+\.[0-9]+(?:\.[0-9]+)?\b", prose(readme)):
        errors.append(f"release note in README: {note}")
    table = re.findall(r"^\| `www-apps/([a-z]+)` \|", readme, re.MULTILINE)
    if table != list(CANONICAL_APPS):
        errors.append("package table is not in the family's order: " + ", ".join(table))
    return errors


def prose(markdown):
    """Drop code, link targets, and URLs, where lowercase names are literal."""
    markdown = re.sub(r"```.*?```", "", markdown, flags=re.DOTALL)
    markdown = re.sub(r"`[^`]*`", "", markdown)
    markdown = re.sub(r"\]\([^)]*\)", "]", markdown)
    return re.sub(r"https?://\S+", "", markdown)


def newest_versions():
    return {app: release_recipes(app)[-1].stem.removeprefix(app + "-").split("-r", 1)[0] for app in APPS}


class ReadmeConsistency(unittest.TestCase):
    def test_readme_matches_newest_releases(self):
        self.assertEqual(readme_errors((ROOT / "README.md").read_text(), newest_versions()), [])
        self.assertEqual(readme_structure_errors((ROOT / "README.md").read_text()), [])

    def test_literal_names_are_allowed(self):
        readme = "Run `imvault --help`, see [Imvault](https://github.com/airencracken/imvault).\n"
        self.assertEqual(readme_errors(readme, {}), [])

    def test_stale_claims_are_rejected(self):
        readme = (ROOT / "README.md").read_text()
        newest = newest_versions()
        mutations = {
            "capitalised": readme + "\nInstall imvault first.\n",
            "out of order": readme.replace("## Update\n", "## Later\n", 1).replace("## Coordinated releases\n", "## Update\n", 1),
            "Also made here must come last": readme + "\n## Afterword\n",
            "release note in README": readme.replace("## Update\n", "## Update\n\nWitmoot 0.18.4 refreshes replies.\n", 1),
            "family's order": readme.replace("| `www-apps/imvault` |", "| `www-apps/imvault-moved` |", 1)
                              + "\n| `www-apps/imvault` | `x` |\n",
        }
        for app, version in newest.items():
            mutations.update({
                f"package table: {app}": readme.replace(f"`www-apps/{app}` | `{version}`", f"`www-apps/{app}` | `0.0.1`"),
                f"pinned to: {app}": readme.replace(f"{app}/blob/v{version}/", f"{app}/blob/v0.0.1/", 1),
            })
        for mutation, mutated in mutations.items():
            with self.subTest(mutation=mutation):
                self.assertNotEqual(mutated, readme, "mutation did not apply")
                expected = mutation.split(":", 1)[0]
                found = readme_errors(mutated, newest) + readme_structure_errors(mutated)
                self.assertTrue(any(expected in error for error in found))


LOOPBACK = "127.0.0.1/32,::1/128"


def run_rename(text, files, rounds=1):
    """Run the newest Imvault recipe's pkg_preinst against fixture files.

    files maps a path under /etc to its contents (None for absent). Returns the
    resulting contents, backups, and the log, after the given number of runs.
    """
    import re as _re
    functions = _re.findall(r"^(imvault_rename_trusted_proxies\(\) \{.*?^\}|pkg_preinst\(\) \{.*?^\})",
                            text, _re.MULTILINE | _re.DOTALL)
    if len(functions) != 2:
        raise AssertionError("the recipe has no rename function and pkg_preinst")
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for name, content in files.items():
            if content is not None:
                path = root / name.lstrip("/")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
                path.chmod(0o600)
        script = "\n".join([
            "die() { printf 'die: %s\\n' \"$*\" >&2; exit 1; }",
            "elog() { printf 'elog: %s\\n' \"$*\"; }",
            f"EROOT={root}", "PV=0.12.0", *functions,
            *(["pkg_preinst || exit 1"] * rounds),
        ])
        result = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            raise AssertionError(result.stderr)
        state = {}
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            state["/" + str(path.relative_to(root))] = (path.read_text(), path.stat().st_mode & 0o777)
        return state, result.stdout


class TrustedProxyRename(unittest.TestCase):
    """The 0.12.0 recipe renames the setting the new server refuses."""

    def setUp(self):
        self.text = release_recipes("imvault")[-1].read_text()

    def rename(self, line, rounds=1):
        state, log = run_rename(self.text, {"/etc/conf.d/imvault": f"IMVAULT_ADDR=127.0.0.1:8080\n{line}\n"}, rounds)
        return state["/etc/conf.d/imvault"][0].splitlines()[1], state, log

    def test_true_becomes_the_loopback_proxy(self):
        for line, want in {
            "IMVAULT_TRUST_PROXY_HEADERS=true": f'IMVAULT_TRUSTED_PROXIES="{LOOPBACK}"',
            'IMVAULT_TRUST_PROXY_HEADERS="TRUE"': f'IMVAULT_TRUSTED_PROXIES="{LOOPBACK}"',
            "export IMVAULT_TRUST_PROXY_HEADERS='1'": f'export IMVAULT_TRUSTED_PROXIES="{LOOPBACK}"',
            "  IMVAULT_TRUST_PROXY_HEADERS=t  # behind caddy": f'  IMVAULT_TRUSTED_PROXIES="{LOOPBACK}"',
        }.items():
            with self.subTest(line=line):
                self.assertEqual(self.rename(line)[0], want)

    def test_other_values_trusted_nobody_and_are_commented_out(self):
        for line in ("IMVAULT_TRUST_PROXY_HEADERS=false", "IMVAULT_TRUST_PROXY_HEADERS=",
                     "IMVAULT_TRUST_PROXY_HEADERS=yes", 'IMVAULT_TRUST_PROXY_HEADERS="$(id)"'):
            with self.subTest(line=line):
                renamed = self.rename(line)[0]
                self.assertTrue(renamed.startswith("# Removed by the 0.12.0 upgrade"), renamed)
                self.assertTrue(renamed.endswith(line), renamed)

    def test_the_shipped_comment_becomes_the_new_example(self):
        self.assertEqual(self.rename("# IMVAULT_TRUST_PROXY_HEADERS=true")[0],
                         f"# IMVAULT_TRUSTED_PROXIES={LOOPBACK}")

    def test_both_configuration_files_are_renamed_and_backed_up(self):
        files = {"/etc/conf.d/imvault": "IMVAULT_TRUST_PROXY_HEADERS=true\n",
                 "/etc/imvault/imvault.env": "IMVAULT_TRUST_PROXY_HEADERS=true\n"}
        state, log = run_rename(self.text, files)
        for name, original in files.items():
            self.assertEqual(state[name][0], f'IMVAULT_TRUSTED_PROXIES="{LOOPBACK}"\n')
            self.assertEqual(state[name + ".pre-0.12.0"], (original, 0o600), "backup keeps contents and mode")
            self.assertIn(name, log)

    def test_the_result_is_what_the_server_reads(self):
        state, _ = run_rename(self.text, {"/etc/conf.d/imvault": "IMVAULT_TRUST_PROXY_HEADERS=true\n"})
        with tempfile.NamedTemporaryFile("w", suffix=".sh") as config:
            config.write(state["/etc/conf.d/imvault"][0])
            config.flush()
            value = subprocess.run(["sh", "-c", f'. "{config.name}" && printf %s "$IMVAULT_TRUSTED_PROXIES"'],
                                   capture_output=True, text=True, check=True).stdout
        self.assertEqual(value, LOOPBACK)
        self.assertNotIn("IMVAULT_TRUST_PROXY_HEADERS=", state["/etc/conf.d/imvault"][0].replace("# Removed", ""))

    def test_untouched_files_and_reinstalls_change_nothing(self):
        state, log = run_rename(self.text, {"/etc/conf.d/imvault": "IMVAULT_ADDR=127.0.0.1:8080\n",
                                            "/etc/imvault/imvault.env": None})
        self.assertEqual(list(state), ["/etc/conf.d/imvault"], "no backup or new file")
        self.assertEqual(log, "")
        for line in ("IMVAULT_TRUST_PROXY_HEADERS=true", "IMVAULT_TRUST_PROXY_HEADERS=false"):
            with self.subTest(line=line):
                once = self.rename(line)
                twice = self.rename(line, rounds=2)
                self.assertEqual(once[0], twice[0])
                self.assertEqual(twice[1]["/etc/conf.d/imvault.pre-0.12.0"][0],
                                 f"IMVAULT_ADDR=127.0.0.1:8080\n{line}\n", "a second run kept the first backup")
                self.assertEqual(twice[2].count("elog:"), 1)

    def test_mutations_are_caught(self):
        mutations = {
            "no rename in preinst": self.text.replace(
                '\timvault_rename_trusted_proxies "${EROOT}/etc/conf.d/imvault"\n', ""),
            "true not recognised": self.text.replace("(1|t|T|TRUE|true|True)", "(yes)"),
            "matches any mention": self.text.replace(
                "grep -Eq '^[[:space:]]*(#[[:space:]]*)?(export[[:space:]]+)?IMVAULT_TRUST_PROXY_HEADERS=' ",
                "grep -q 'IMVAULT_TRUST_PROXY_HEADERS' "),
        }
        for name, mutated in mutations.items():
            with self.subTest(mutation=name):
                self.assertNotEqual(mutated, self.text, "mutation did not apply")
                suite = unittest.TestSuite()
                for test in ("test_true_becomes_the_loopback_proxy", "test_both_configuration_files_are_renamed_and_backed_up",
                             "test_untouched_files_and_reinstalls_change_nothing"):
                    case = TrustedProxyRename(test)
                    case.setUp = (lambda c=case, m=mutated: setattr(c, "text", m))
                    suite.addTest(case)
                with open(os.devnull, "w") as output:
                    result = unittest.TextTestRunner(stream=output).run(suite)
                self.assertFalse(result.wasSuccessful(), "mutation survived")


def write_fixture(source, app, bin_default):
    """Create the contrib files src_install reads, shaped like upstream's."""
    upper = app.upper()
    command = " serve" if app == "songstead" else ""
    files = {
        f"contrib/openrc/{app}": f'#!/sbin/openrc-run\n: "${{{upper}_BIN:={bin_default}}}"\n'
                                 f'command="${{{upper}_BIN}}"\n',
        f"contrib/openrc/{app}.confd": f"# {upper}_ADDR=127.0.0.1:8080\n",
        f"contrib/logrotate/{app}": f"/var/log/{app}.log {{\n\tweekly\n}}\n",
        f"contrib/systemd/{app}.service": "[Service]\nStandardOutput=journal\nStandardError=journal\n"
                                          f"SyslogIdentifier={app}\nExecStart=/usr/local/bin/{app}{command}\n",
        f"contrib/systemd/{app}.env": f"# {upper}_ADDR=127.0.0.1:8080\n",
    }
    if app == "witmoot":
        # Upstream names the address in every service file; see test-install.sh.
        files[f"contrib/openrc/{app}"] = (f'#!/sbin/openrc-run\n: "${{{upper}_BIN:={bin_default}}}"\n'
                                          ': "${WITMOOT_ADDR:=127.0.0.1:8082}"\n'
                                          f'command="${{{upper}_BIN}}"\n')
        files[f"contrib/openrc/{app}.confd"] = '# Witmoot settings\nWITMOOT_ADDR="127.0.0.1:8082"\n'
        files[f"contrib/systemd/{app}.env"] = '# Witmoot settings\nWITMOOT_ADDR="127.0.0.1:8082"\n'
    if app == "songstead":
        files["contrib/systemd/songstead-sandbox.conf"] = "[Service]\nExecStart=\nExecStart=/usr/local/bin/songstead sandbox\n"
    if app == "imvault":
        files.update({
            "contrib/systemd/imvault-backup.service": "[Service]\nExecStart=/usr/local/bin/imvault backup --output-dir /var/backups/imvault --keep 7\n",
            "contrib/systemd/imvault-backup.timer": "[Timer]\nOnCalendar=*-*-* 03:00:00\n",
            "contrib/cron/imvault-backup": "17 3 * * * root /usr/bin/imvault backup --output-dir /var/backups/imvault --keep 7\n",
        })
    for name, content in files.items():
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)


class StagedInstallCheck(unittest.TestCase):
    """The install check must reject the packaging regressions it exists for."""

    def run_check(self, app, text, bin_default, files=None):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            source = work / "source"
            write_fixture(source, app, bin_default)
            for name, content in (files or {}).items():
                (source / name).write_text(content)
            recipe = work / app / f"{app}-1.2.3.ebuild"
            recipe.parent.mkdir()
            recipe.write_text(text)
            if 'doinfo "' in text:
                docs = source / "docs"
                docs.mkdir(exist_ok=True)
                (docs / f"{app}.1").write_text(f".TH {app.upper()} 1\n.SH NAME\n{app}\n")
                (docs / f"{app}.texi").write_text(
                    f"\\input texinfo\n@setfilename {app}.info\n@node Top\n@top {app}\n@bye\n"
                )
            return subprocess.run(["bash", str(ROOT / "scripts/test-install.sh"), str(recipe), str(source)],
                                  capture_output=True, text=True, timeout=30)

    def test_current_recipes_pass(self):
        for app, default in (("imvault", "/usr/bin/imvault"), ("witmoot", "/usr/local/bin/witmoot"),
                             ("songstead", "/usr/local/bin/songstead")):
            for recipe in (release_recipes(app)[-1], ROOT / "www-apps" / app / f"{app}-9999.ebuild"):
                with self.subTest(recipe=recipe.name):
                    result = self.run_check(app, recipe.read_text(), default)
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_historical_systemd_address_syntax_passes(self):
        for version in ("0.10.0", "0.14.0", "0.18.0", newest_versions()["witmoot"]):
            recipe = ROOT / "www-apps/witmoot" / f"witmoot-{version}.ebuild"
            for value in ('127.0.0.1:8082', '"127.0.0.1:8082"'):
                with self.subTest(version=version, value=value):
                    result = self.run_check("witmoot", recipe.read_text(), "/usr/local/bin/witmoot",
                                            {"contrib/systemd/witmoot.env": f"WITMOOT_ADDR={value}\n"})
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_systemd_addresses_are_rejected(self):
        recipe = release_recipes("witmoot")[-1]
        values = ('"127.0.0.1:8082', '127.0.0.1:8082"', '"0.0.0.0:8082"',
                  ':8082', '127x0x0x1:8082', '127.0.0.1:8083',
                  '"127.0.0.1:8082"; touch unexpected')
        for value in values:
            with self.subTest(value=value):
                result = self.run_check("witmoot", recipe.read_text(), "/usr/local/bin/witmoot",
                                        {"contrib/systemd/witmoot.env": f"WITMOOT_ADDR={value}\n"})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("systemd environment file does not set the Witmoot address", result.stderr)

    def test_mutations_are_caught(self):
        text = release_recipes("witmoot")[-1].read_text()
        initd_rewrite = ("\tsed 's|/usr/local/bin/witmoot|/usr/bin/witmoot|g' \\\n"
                         "\t\tcontrib/openrc/witmoot > \"${T}/witmoot.initd\" || die\n"
                         "\tnewinitd \"${T}/witmoot.initd\" witmoot\n")
        mutations = {
            "/usr/local/bin": text.replace(initd_rewrite, "\tnewinitd contrib/openrc/witmoot witmoot\n"),
            "compressed": text.replace('\tdocompress -x "/usr/share/doc/${PF}/examples"\n', ""),
            "mode 0600": text.replace("fperms 0600 /etc/conf.d/witmoot", "fperms 0644 /etc/conf.d/witmoot"),
            "world-readable": text.replace("fperms 0600 /etc/witmoot/witmoot.env",
                                           "fperms 0644 /etc/witmoot/witmoot.env"),
            "systemd executable": text.replace("contrib/systemd/witmoot.service > ",
                                               "contrib/systemd/witmoot.service | sed 's|/usr/bin|/opt|' > "),
            "logrotate": text.replace("\tapp-admin/logrotate\n\tapp-misc", "\tapp-misc"),
            "OpenRC configuration does not set the Witmoot address": text.replace(
                "\tnewconfd contrib/openrc/witmoot.confd witmoot\n",
                "\tsed '/^WITMOOT_ADDR=/d' contrib/openrc/witmoot.confd > \"${T}/witmoot.confd\" || die\n"
                "\tnewconfd \"${T}/witmoot.confd\" witmoot\n"),
            "OpenRC service does not default the Witmoot address": text.replace(
                "contrib/openrc/witmoot > \"${T}/witmoot.initd\"",
                "contrib/openrc/witmoot | sed 's|127.0.0.1:8082||' > \"${T}/witmoot.initd\""),
            "systemd environment file does not set the Witmoot address": text.replace(
                "\tnewins contrib/systemd/witmoot.env witmoot.env\n",
                "\tsed 's|127.0.0.1:8082|:8082|' contrib/systemd/witmoot.env > \"${T}/witmoot.env\" || die\n"
                "\tnewins \"${T}/witmoot.env\" witmoot.env\n"),
        }
        for expected, mutated in mutations.items():
            with self.subTest(mutation=expected):
                self.assertNotEqual(mutated, text, "mutation did not apply")
                result = self.run_check("witmoot", mutated, "/usr/local/bin/witmoot")
                self.assertNotEqual(result.returncode, 0, "mutation survived")
                self.assertIn(expected, result.stderr)


def folkweave_ffmpeg_errors(text):
    """Return problems with Folkweave's optional ffmpeg poster support."""
    errors = []
    iuse = re.search(r'^IUSE="([^"]*)"', text, re.MULTILINE)
    flags = iuse[1].split() if iuse else []
    if "+ffmpeg" in flags:
        errors.append("ffmpeg must stay off by default")
    elif "ffmpeg" not in flags:
        errors.append("ffmpeg is not an optional USE flag")
    rdepend = re.search(r'^RDEPEND="([^"]*)"', text, re.MULTILINE)
    if rdepend is None or not re.search(r"(?m)^\s*ffmpeg\? \( media-video/ffmpeg \)$", rdepend[1]):
        errors.append("ffmpeg is not a conditional runtime dependency")
    elif re.search(r"(?m)^\s*media-video/ffmpeg$", rdepend[1]):
        errors.append("ffmpeg must not be unconditional")
    return errors


class FolkweaveClipPosters(unittest.TestCase):
    """Folkweave 0.17.0 makes clip posters with ffmpeg when it is on PATH."""

    def recipes(self):
        package = ROOT / "www-apps" / "folkweave"
        newest = release_recipes("folkweave")[-1]
        version = VERSION.fullmatch(newest.stem.removeprefix("folkweave-"))[1]
        self.assertGreaterEqual(tuple(map(int, version.split("."))), (0, 17, 0))
        return [newest, package / "folkweave-9999.ebuild"]

    def test_newest_and_live_recipes_offer_optional_ffmpeg(self):
        for recipe in self.recipes():
            with self.subTest(recipe=recipe.name):
                self.assertEqual(folkweave_ffmpeg_errors(recipe.read_text()), [])

    def test_mutations_are_caught(self):
        text = self.recipes()[0].read_text()
        mutations = {
            "ffmpeg is not an optional USE flag": text.replace('IUSE="ffmpeg ', 'IUSE="', 1),
            "ffmpeg must stay off by default": text.replace('IUSE="ffmpeg ', 'IUSE="+ffmpeg ', 1),
            "ffmpeg is not a conditional runtime dependency":
                text.replace("\tffmpeg? ( media-video/ffmpeg )\n", "", 1),
            "ffmpeg must not be unconditional":
                text.replace("\tffmpeg? ( media-video/ffmpeg )\n",
                             "\tffmpeg? ( media-video/ffmpeg )\n\tmedia-video/ffmpeg\n", 1),
        }
        for expected, mutated in mutations.items():
            with self.subTest(mutation=expected):
                self.assertNotEqual(mutated, text, "mutation did not apply")
                self.assertIn(expected, folkweave_ffmpeg_errors(mutated))


if __name__ == "__main__":
    unittest.main(verbosity=2)
