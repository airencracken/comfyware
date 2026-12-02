#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Compare published releases, the overlay, and the deployed website."""

from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
HOUSEHOLD_APPS = ("folkweave", "imvault", "songstead", "tidings", "witmoot")
APP_GUIDES = {app: ("deployment.md", "automatic-backups.md", "suite.md") for app in HOUSEHOLD_APPS}
APP_GUIDES.update(overlook=("deployment.md",), comfysso=("deployment.md",))
APPS = tuple(APP_GUIDES)
PUBLIC_PROJECTS = (*APPS, "comfylib")
NAMES = set(PUBLIC_PROJECTS) | {"comfylib/oidc", "arise"}
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z")
API = "https://api.github.com"
SITE_CATALOG = "https://raw.githubusercontent.com/airencracken/comfyware_org/master/scripts/site/releases.json"
LIVE_SITE = "https://comfyware.org/"
MAX_RESPONSE_SIZE = 1 << 20


def versions(value, names, source):
    if not isinstance(value, dict) or set(value) != set(names):
        raise ValueError(f"{source} has unexpected projects")
    if any(not isinstance(version, str) or not VERSION.fullmatch(version) for version in value.values()):
        raise ValueError(f"{source} contains an invalid release version")
    return value


def validate(value, root):
    if (not isinstance(value, dict) or set(value) != {"schema", "releases"}
            or type(value["schema"]) is not int or value["schema"] != 1):
        raise ValueError("Invalid release catalog schema")
    releases = versions(value["releases"], NAMES, "Overlay release catalog")
    readme = (root / "README.md").read_text()
    for app, guides in APP_GUIDES.items():
        recipes = [path for path in (root / "www-apps" / app).glob(app + "-*.ebuild")
                   if not path.name.endswith("-9999.ebuild")]
        published = [path.stem.removeprefix(app + "-").split("-r")[0] for path in recipes]
        if not published or max(published, key=lambda v: tuple(map(int, v.split(".")))) != releases[app]:
            raise ValueError(f"{app}: current recipe differs from release catalog")
        if f"| `www-apps/{app}` | `{releases[app]}` |" not in readme:
            raise ValueError(f"{app}: installation table differs from release catalog")
        for guide in guides:
            pattern = rf"https://github\.com/airencracken/{app}/blob/v([^/]+)/docs/{re.escape(guide)}"
            if set(re.findall(pattern, readme)) != {releases[app]}:
                raise ValueError(f"{app}: {guide} link differs from release catalog")
    return releases


class ReleaseLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.releases = {}

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        project = fields.get("data-release")
        if tag != "a" or project not in PUBLIC_PROJECTS:
            return
        prefix = f"https://github.com/airencracken/{project}/releases/tag/v"
        href = fields.get("href") or ""
        version = href.removeprefix(prefix)
        if project in self.releases or not href.startswith(prefix) or not VERSION.fullmatch(version):
            raise ValueError(f"{project}: invalid or duplicated release link on the deployed website")
        self.releases[project] = version


def read_public(url):
    request = Request(url, headers={"User-Agent": "Comfyware-Release-Parity", "Cache-Control": "no-cache"})
    if url.startswith(API + "/") and (token := os.environ.get("GITHUB_TOKEN")):
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urlopen(request, timeout=12) as response:
        body = response.read(MAX_RESPONSE_SIZE + 1)
    if len(body) > MAX_RESPONSE_SIZE:
        raise ValueError(f"Response exceeds the size limit at {url}")
    return body.decode("utf-8")


def latest(project, fetch):
    url = f"{API}/repos/airencracken/{project}/releases/latest"
    data = json.loads(fetch(url))
    if not isinstance(data, dict) or data.get("draft") is not False or data.get("prerelease") is not False:
        raise ValueError(f"{project}: GitHub did not report a stable public release")
    tag = data.get("tag_name")
    if not isinstance(tag, str) or not tag.startswith("v") or not VERSION.fullmatch(tag[1:]):
        raise ValueError(f"{project}: GitHub reported an invalid release tag")
    return tag[1:]


def audit(root, fetch):
    overlay = validate(json.loads((root / "release-catalog.json").read_text()), root)
    website = versions(json.loads(fetch(SITE_CATALOG)), PUBLIC_PROJECTS, "Website release catalog")
    links = ReleaseLinks()
    links.feed(fetch(LIVE_SITE))
    links.close()
    deployed = versions(links.releases, PUBLIC_PROJECTS, "Deployed website")
    return {
        project: (latest(project, fetch), overlay[project], website[project], deployed[project])
        for project in PUBLIC_PROJECTS
    }


def main():
    try:
        results = audit(ROOT, read_public)
    except (OSError, ValueError) as error:
        print(f"Could not verify release parity. {error}", file=sys.stderr)
        return 2
    print(f"{'Project':<12} {'GitHub':<10} {'Overlay':<10} {'Site repo':<10} {'Live site':<10}")
    drift = []
    for project, releases in results.items():
        print(f"{project:<12} " + " ".join(f"{version:<10}" for version in releases))
        if len(set(releases)) != 1:
            drift.append(project)
    if drift:
        print("Version drift for " + ", ".join(drift), file=sys.stderr)
    return int(bool(drift))


if __name__ == "__main__":
    raise SystemExit(main())
