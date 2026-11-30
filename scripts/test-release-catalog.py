#!/usr/bin/env python3
"""Keep the release catalog, current recipes and installation table aligned."""
import copy
from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from release_catalog import API, LIVE_SITE, MAX_RESPONSE_SIZE, NAMES, PUBLIC_PROJECTS, ROOT, SITE_CATALOG, audit, main, read_public, validate


class CatalogTests(unittest.TestCase):
    def test_current_release_contract(self):
        validate(json.loads((ROOT / "release-catalog.json").read_text()), ROOT)

    def test_schema_and_version_mutations_are_rejected(self):
        original = json.loads((ROOT / "release-catalog.json").read_text())
        cases = []
        for version in (None, True, 1, "01.2.3", "1.2", "1.2.3\n", "../1.2.3", "1.2.3;id", "999.999.999"):
            value = copy.deepcopy(original)
            value["releases"]["imvault"] = version
            cases.append(value)
        for key in NAMES:
            value = copy.deepcopy(original)
            del value["releases"][key]
            cases.append(value)
        for schema in (True, 0, 2, "1"):
            value = copy.deepcopy(original)
            value["schema"] = schema
            cases.append(value)
        for value in cases:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate(value, ROOT)

    def test_stale_operator_guide_link_is_detected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "www-apps").symlink_to(ROOT / "www-apps", target_is_directory=True)
            data = json.loads((ROOT / "release-catalog.json").read_text())
            version = data["releases"]["imvault"]
            readme = (ROOT / "README.md").read_text().replace(
                f"/imvault/blob/v{version}/docs/suite.md", "/imvault/blob/v0.0.1/docs/suite.md")
            (root / "README.md").write_text(readme)
            with self.assertRaisesRegex(ValueError, "suite.md link differs"):
                validate(data, root)


class PublicParityTests(unittest.TestCase):
    def setUp(self):
        self.overlay = json.loads((ROOT / "release-catalog.json").read_text())["releases"]
        self.expected = {name: self.overlay[name] for name in PUBLIC_PROJECTS}
        self.links = {
            name: f'<a data-release="{name}" href="https://github.com/airencracken/{name}/releases/tag/v{version}">{name}</a>'
            for name, version in self.expected.items()
        }
        self.responses = {
            self.latest_url(name): json.dumps({"tag_name": f"v{version}", "draft": False, "prerelease": False})
            for name, version in self.expected.items()
        }
        self.responses[SITE_CATALOG] = json.dumps(self.expected)
        self.responses[LIVE_SITE] = "\n".join(self.links.values())

    def latest_url(self, name):
        return f"{API}/repos/airencracken/{name}/releases/latest"

    def test_all_four_sources_are_read_without_changing_the_overlay(self):
        catalog = ROOT / "release-catalog.json"
        original = catalog.read_bytes()
        seen = []

        def fetch(url):
            seen.append(url)
            return self.responses[url]

        results = audit(ROOT, fetch)
        self.assertCountEqual(seen, self.responses)
        self.assertEqual(results, {key: (version,) * 4 for key, version in self.expected.items()})
        self.assertEqual(catalog.read_bytes(), original)

    def test_mismatched_github_website_catalog_and_live_site_are_distinguished(self):
        self.responses[self.latest_url("imvault")] = json.dumps(
            {"tag_name": "v999.2.3", "draft": False, "prerelease": False})
        self.responses[SITE_CATALOG] = json.dumps(self.expected | {"witmoot": "999.2.3"})
        self.responses[LIVE_SITE] = self.responses[LIVE_SITE].replace(
            f'/tidings/releases/tag/v{self.expected["tidings"]}', "/tidings/releases/tag/v999.2.3")
        results = audit(ROOT, self.responses.__getitem__)
        self.assertEqual(results["imvault"], ("999.2.3",) + (self.expected["imvault"],) * 3)
        self.assertEqual(results["witmoot"], (self.expected["witmoot"],) * 2 + ("999.2.3", self.expected["witmoot"]))
        self.assertEqual(results["tidings"], (self.expected["tidings"],) * 3 + ("999.2.3",))

    def test_missing_malformed_or_adversarial_sources_fail(self):
        cases = [
            (SITE_CATALOG, json.dumps(self.expected | {"arise": "1.2.3"})),
            (SITE_CATALOG, json.dumps(self.expected | {"witmoot": "1.2.3\n"})),
            (LIVE_SITE, self.responses[LIVE_SITE] + self.links["imvault"]),
            (LIVE_SITE, self.responses[LIVE_SITE].replace(self.links["witmoot"], "")),
            (LIVE_SITE, self.responses[LIVE_SITE].replace("github.com/airencracken/tidings", "evil.example/tidings")),
        ]
        for data in (
            {"tag_name": "v1.2.3", "draft": True, "prerelease": False},
            {"tag_name": "v1.2.3", "draft": False, "prerelease": True},
            {"tag_name": "v1.2.3/../something", "draft": False, "prerelease": False},
            [],
        ):
            cases.append((self.latest_url("imvault"), json.dumps(data)))
        for source, payload in cases:
            with self.subTest(source=source, payload=payload[:80]), self.assertRaises(ValueError):
                audit(ROOT, (self.responses | {source: payload}).__getitem__)

    def test_http_credentials_are_github_only_and_responses_are_bounded(self):
        requested = []

        def open_request(request, timeout):
            self.assertEqual(timeout, 12)
            requested.append(request)
            return BytesIO(b"x" * (MAX_RESPONSE_SIZE + 1) if request.full_url == LIVE_SITE else b"{}")

        with patch("release_catalog.urlopen", side_effect=open_request), patch.dict(
            "os.environ", {"GITHUB_TOKEN": "fake-test-token"}
        ):
            self.assertEqual(read_public(self.latest_url("comfylib")), "{}")
            self.assertEqual(read_public(SITE_CATALOG), "{}")
            with self.assertRaisesRegex(ValueError, "size limit"):
                read_public(LIVE_SITE)
        self.assertEqual(requested[0].get_header("Authorization"), "Bearer fake-test-token")
        self.assertNotIn("Authorization", requested[0].headers)
        self.assertTrue(all(request.get_header("Authorization") is None for request in requested[1:]))

    def test_status_codes_distinguish_pass_drift_and_unverified_sources(self):
        matched = audit(ROOT, self.responses.__getitem__)
        drifted = matched | {"tidings": ("0.99.0",) + matched["tidings"][1:]}
        for data, error, status in ((matched, None, 0), (drifted, None, 1), (None, OSError("timeout"), 2)):
            with self.subTest(status=status), patch("release_catalog.audit", return_value=data, side_effect=error):
                with redirect_stdout(StringIO()) as output, redirect_stderr(StringIO()) as errors:
                    self.assertEqual(main(), status)
                if status == 1:
                    self.assertIn("Version drift for tidings", errors.getvalue())
                if status == 2:
                    self.assertEqual(output.getvalue(), "")
                    self.assertIn("Could not verify release parity", errors.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
