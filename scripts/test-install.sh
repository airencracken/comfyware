#!/usr/bin/env bash
# SPDX-License-Identifier: AGPL-3.0-or-later
# Exercise src_install in an unprivileged staging directory. Portage owns the
# helper implementations and account ownership; this checks the recipe's output.
fail() { printf '%s\n' "$*" >&2; exit 1; }
[[ $# == 2 ]] || fail 'Usage: test-install.sh EBUILD SOURCE_DIRECTORY'
ebuild=$(realpath "$1") || exit 1
source_dir=$(realpath "$2") || exit 1
PF=$(basename "$ebuild" .ebuild)
# Staged release recipes live outside www-apps, so use the recipe's filename.
PN=${PF%%-[0-9]*}
case "$PN" in imvault|witmoot|songstead|folkweave|tidings|overlook|comfysso) ;; *) fail 'Expected a Comfyware application ebuild.' ;; esac
# The sourced ebuild reads these Portage variables.
# shellcheck disable=SC2034
{
	PVR=${PF#"$PN"-}
	PV=${PVR%-r[0-9]*}
	P=$PN-$PV
}
[[ $PVR =~ ^([0-9]+\.[0-9]+\.[0-9]+(-r[0-9]+)?|9999)$ ]] || fail 'Invalid ebuild version.'
work=$(mktemp -d) || exit 1
trap 'rm -rf "$work"' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
ED="$work/image"
T="$work/temp"
# shellcheck disable=SC2034
WORKDIR="$work"
mkdir -p "$ED" "$T" "$work/source" || exit 1
examples=contrib
case "$PN" in folkweave|tidings|overlook|comfysso) examples=deploy ;; esac
cp -R "$source_dir/$examples" "$work/source/" || exit 1
for manual in "$PN.1" "$PN.texi"; do
	if [[ -f "$source_dir/docs/$manual" ]]; then
		install -Dm0644 "$source_dir/docs/$manual" "$work/source/docs/$manual" || exit 1
	fi
done
cd "$work/source" || exit 1
printf '#!/bin/sh\nexit 0\n' > "$PN" || exit 1
chmod 0755 "$PN" || exit 1
if [[ $PN == comfysso ]]; then
	cp "$PN" comfysso-dex || exit 1
fi

die() { fail "src_install failed${1:+: $*}"; }
inherit() { :; }
einstalldocs() { :; }
newdoc() { [[ $PN == comfysso && $2 == DEX-LICENSE ]] || die "Unexpected newdoc call"; }
dodoc() {
	if [[ $PN == songstead && "$*" == *songstead-sandbox.conf* ]]; then
		grep -qx 'ExecStart=/usr/bin/songstead sandbox' "$1" || die 'Sandbox drop-in executable is incorrect.'
		printf 'sandbox drop-in\n' > "$work/sandbox-dropin" || die
	fi
}
docinto() { :; }
doman() { install -Dm0644 "$1" "$ED/usr/share/man/man1/$(basename "$1")" || die; }
doinfo() { install -Dm0644 "$1" "$ED/usr/share/info/$(basename "$1")" || die; }
docompress() {
	[[ $1 == -x ]] || die 'docompress without -x is unexpected here'
	shift
	printf '%s\n' "$@" >> "$work/docompress-skip" || die 'could not record docompress'
}
fowners() { :; } # Actual ownership requires the service accounts and Portage.
elog() { :; }
ego() { die "ego must not run during src_install: $*"; }
insinto() { install_dir=$1; }
newins() { install -Dm0644 "$1" "$ED$install_dir/$2" || die; }
newinitd() { install -Dm0755 "$1" "$ED/etc/init.d/$2" || die; }
newconfd() { install -Dm0644 "$1" "$ED/etc/conf.d/$2" || die; }
dobin() {
	local binary
	for binary in "$@"; do
		install -Dm0755 "$binary" "$ED/usr/bin/$(basename "$binary")" || die
	done
}
keepdir() { mkdir -p "$ED$1" || die; }
fperms() { chmod "$1" "$ED$2" || die; }
systemd_dounit() { install -Dm0644 "$1" "$ED/usr/lib/systemd/system/$(basename "$1")" || die; }

# shellcheck source=/dev/null
source "$ebuild" || fail 'Could not load ebuild.'
[[ " $RDEPEND " == *app-admin/logrotate* ]] || fail "$PF does not depend on logrotate."
[[ " $RDEPEND " == *app-misc/ca-certificates* ]] || fail "$PF needs system CA certificates for outbound HTTPS and TLS mail."
if [[ " ${IUSE:-} " == *" bubblewrap "* ]]; then
	[[ " $RDEPEND " == *'bubblewrap? ( >=sys-apps/bubblewrap-0.8[-suid(-)] )'* ]] || fail 'Optional Bubblewrap dependency must be at least 0.8 and reject setuid builds.'
fi
if grep -q '^[[:space:]]*doinfo ' "$ebuild"; then
	makeinfo --no-split -o "$T/$PN.info" "docs/$PN.texi" || fail 'Could not compile the Info manual.'
fi
src_install || fail "$PF src_install failed."
if [[ -f $T/$PN.info ]]; then
	cmp "docs/$PN.1" "$ED/usr/share/man/man1/$PN.1" || fail 'Manual page is missing or altered.'
	cmp "$T/$PN.info" "$ED/usr/share/info/$PN.info" || fail 'Info manual is missing or altered.'
elif [[ $PN == overlook && -f docs/overlook.1 ]]; then
	cmp docs/overlook.1 "$ED/usr/share/man/man1/overlook.1" || fail 'Overlook manual is missing or altered.'
fi
if [[ $PN == songstead && " ${IUSE:-} " == *" bubblewrap "* ]]; then
	[[ -e $work/sandbox-dropin ]] || fail 'Songstead sandbox drop-in is missing.'
fi
cmp "$examples/logrotate/$PN" "$ED/etc/logrotate.d/$PN" || fail 'Packaged logrotate rule is missing or altered.'
[[ $(stat -c %a "$ED/etc/logrotate.d/$PN") == 644 ]] || fail 'Logrotate rule is not mode 0644.'
[[ -x $ED/etc/init.d/$PN ]] || fail 'OpenRC service is missing.'
if [[ $PN != comfysso ]]; then
	[[ -s $ED/etc/conf.d/$PN ]] || fail 'OpenRC settings are missing.'
	[[ $(stat -c %a "$ED/etc/conf.d/$PN") == 600 ]] || fail 'OpenRC configuration must be mode 0600 to protect credentials.'
fi
# The init script must start the packaged binary, whatever upstream's
# source-install default is.
initd="$ED/etc/init.d/$PN"
grep -q '/usr/local/bin' "$initd" && fail 'OpenRC service still refers to /usr/local/bin.'
case "$PN" in
folkweave|tidings|overlook)
 grep -qx "command=\"/usr/bin/$PN\"" "$initd" || fail 'OpenRC service does not use /usr/bin.'
 ;;
comfysso)
 grep -qx 'command="/usr/bin/comfysso-dex"' "$initd" || fail 'OpenRC must start the bundled Dex binary.'
 grep -qx 'export DEX_SESSIONS_ENABLED=true' "$initd" || fail 'OpenRC must enable shared sessions.'
 [[ -x $ED/usr/bin/comfysso-dex ]] || fail 'Bundled Dex binary is missing.'
 ;;
*)
grep -Eq "^: \"\\\$\{[A-Z]+_BIN:=/usr/bin/$PN\}\"$" "$initd" || fail 'OpenRC service does not default to /usr/bin.'
 ;;
esac
[[ -x $ED/usr/bin/$PN ]] || fail 'Executable is missing from /usr/bin.'
[[ -d $ED/var/lib/$PN && $(stat -c %a "$ED/var/lib/$PN") == 700 ]] || fail 'Application data directory must be mode 0700.'
env_file="$ED/etc/$PN/$PN.env"
if [[ $PN != comfysso ]]; then
	[[ -s $env_file ]] || fail 'systemd environment file is missing.'
	case $(stat -c %a "$env_file") in
	600|640) ;;
	*) fail 'systemd environment file must not be world-readable; it can hold credentials.' ;;
	esac
fi
grep -qx "/usr/share/doc/$PF/examples" "$work/docompress-skip" 2>/dev/null || fail 'Proxy examples would be installed compressed.'
unit="$ED/usr/lib/systemd/system/$PN.service"
if [[ $PN == comfysso ]]; then
 grep -qx 'ExecStart=/usr/bin/comfysso-dex serve dex.json' "$unit" || fail 'systemd must start Dex with the private config.'
 grep -qx 'Environment=DEX_SESSIONS_ENABLED=true' "$unit" || fail 'systemd must enable shared sessions.'
elif [[ $PN == songstead || $PN == folkweave || $PN == tidings ]]; then
 grep -qx "ExecStart=/usr/bin/$PN serve" "$unit" || fail 'Application systemd command is incorrect.'
else
grep -Eq "^ExecStart=(\"/usr/bin/$PN\"|/usr/bin/$PN)$" "$unit" || fail 'systemd executable is not under /usr/bin.'
fi
if [[ $PN != folkweave && $PN != tidings ]]; then
for setting in StandardOutput=journal StandardError=journal "SyslogIdentifier=$PN"; do
	grep -qx "$setting" "$unit" || fail "Packaged systemd unit is missing $setting."
done
fi
# Witmoot 0.24.0 moved the binary's built-in default address. Installed hosts
# must keep listening where they did, so every packaged service file names the
# address itself instead of relying on that default.
if [[ $PN == witmoot ]]; then
	grep -qx 'WITMOOT_ADDR="127.0.0.1:8082"' "$ED/etc/conf.d/witmoot" || fail 'OpenRC configuration does not set the Witmoot address explicitly.'
	# shellcheck disable=SC2016 # The literal init-script line, not an expansion.
	grep -qx ': "${WITMOOT_ADDR:=127.0.0.1:8082}"' "$initd" || fail 'OpenRC service does not default the Witmoot address explicitly.'
	# Older source releases use the equivalent unquoted systemd value.
	grep -Eq '^WITMOOT_ADDR=("127\.0\.0\.1:8082"|127\.0\.0\.1:8082)$' "$env_file" || fail 'systemd environment file does not set the Witmoot address explicitly.'
fi
if [[ $PN == imvault && -f contrib/systemd/imvault-backup.service ]]; then
	grep -qx 'ExecStart=/usr/bin/imvault backup --output-dir /var/backups/imvault --keep 7' "$ED/usr/lib/systemd/system/imvault-backup.service" || fail 'Packaged backup command is incorrect.'
	cmp contrib/systemd/imvault-backup.timer "$ED/usr/lib/systemd/system/imvault-backup.timer" || fail 'Packaged backup timer differs.'
	[[ ! -e $ED/etc/cron.d/imvault-backup ]] || fail 'Package enables cron backups without consent.'
fi
printf '%s: staged binary, OpenRC, logrotate, and journald checks passed.\n' "$PF"
