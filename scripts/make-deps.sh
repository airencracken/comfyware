#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Build a go-module.eclass dependency archive from an upstream source release.
fail() { printf '%s\n' "$*" >&2; exit 1; }
[[ $# == 4 || $# == 5 ]] || fail 'Usage: make-deps.sh APP VERSION SOURCE.tar.gz OUTPUT_DIRECTORY [DEX_SOURCE.tar.gz]'
app=$1
version=$2
case "$app" in imvault|witmoot|songstead|folkweave|tidings|overlook|comfysso) ;; *) fail 'Choose a Comfyware application.' ;; esac
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail 'Version must have the form X.Y.Z.'
source_archive=$(realpath "$3") || exit 1
dex_archive=
if [[ $app == comfysso ]]; then
	[[ $# == 5 ]] || fail 'ComfySSO requires the Dex source archive.'
	dex_archive=$(realpath "$5") || exit 1
elif [[ $# == 5 ]]; then
	fail 'Only ComfySSO takes an additional source archive.'
fi
mkdir -p "$4" || exit 1
output_dir=$(realpath "$4") || exit 1
output="$output_dir/$app-$version-deps.tar.xz"
[[ ! -e $output && ! -L $output ]] || fail "Refusing to overwrite $output"
# Stage on the destination filesystem, then publish with an exclusive link.
# Neither concurrent builders nor dangling symlinks may replace a bundle.
work=$(mktemp -d "$output_dir/.make-deps.XXXXXX") || exit 1
trap 'rm -rf "$work"' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
# Resolve the release modules even when the caller has a development workspace.
export GOWORK=off
resolve_modules() (
	mkdir "$work/$2" || exit 1
	tar -xzf "$1" -C "$work/$2" --strip-components=1 || exit 1
	cd "$work/$2" || exit 1
	[[ -f go.mod && -f go.sum ]] || fail 'Source archive must contain go.mod and go.sum.'
	cp go.mod "$work/original.mod" || exit 1
	cp go.sum "$work/original.sum" || exit 1
	GOTOOLCHAIN=local GOMODCACHE="$work/go-mod" go mod download -modcacherw || exit 1
	GOTOOLCHAIN=local GOMODCACHE="$work/go-mod" go mod verify || exit 1
	cmp go.mod "$work/original.mod" || fail 'Dependency resolution changed go.mod.'
	cmp go.sum "$work/original.sum" || fail 'Dependency resolution changed go.sum.'
)
resolve_modules "$source_archive" source || exit 1
if [[ -n $dex_archive ]]; then
	resolve_modules "$dex_archive" dex || exit 1
fi
# Normalize archive ownership and timestamps.
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --format=gnu \
	-cf "$work/deps.tar" -C "$work" go-mod || exit 1
xz -T2 -9 -c "$work/deps.tar" > "$work/deps.tar.xz" || exit 1
ln -T "$work/deps.tar.xz" "$output" || fail "Refusing to overwrite $output"
printf 'Created %s\n' "$output"
