# Copyright 2026 Marcus J. Hildum
# SPDX-License-Identifier: AGPL-3.0-or-later

EAPI=8

inherit go-module systemd toolchain-funcs

DESCRIPTION="Optional shared OpenID Connect sign-in for Comfyware"
HOMEPAGE="https://github.com/airencracken/comfysso"
SRC_URI="
	https://github.com/airencracken/comfysso/releases/download/v${PV}/${PN}_${PV}_source.tar.gz
	https://github.com/airencracken/comfyware/releases/download/${P}/${P}-deps.tar.xz
	https://github.com/dexidp/dex/archive/75eb19238e10fc4750e7efb05a4031b254b04029.tar.gz -> dex-2.46.1-75eb192.tar.gz
"
S="${WORKDIR}/${PN}_${PV}_source"

DEX_S="${WORKDIR}/dex-75eb19238e10fc4750e7efb05a4031b254b04029"

LICENSE="AGPL-3+ Apache-2.0 0BSD BSD BSD-2 MIT public-domain"
SLOT="0"
KEYWORDS="~amd64 ~arm64"
IUSE="test"
RESTRICT="!test? ( test )"
DOCS=( README.md )

RDEPEND="
	acct-group/comfysso
	acct-user/comfysso
	app-admin/logrotate
	app-misc/ca-certificates
"
BDEPEND+="
	>=dev-lang/go-1.27.5
	acct-group/comfysso
	acct-user/comfysso
"

src_configure() {
	go-module_src_configure
}

src_compile() {
	CGO_ENABLED=0 ego build -trimpath -ldflags "-X main.version=${PV}" -o comfysso .
	tc-export CC
	pushd "${DEX_S}" >/dev/null || die
	CGO_ENABLED=1 ego build -trimpath -tags "netgo osusergo sqlite_omit_load_extension" \
		-ldflags "-X main.version=v2.46.1" -o "${S}/comfysso-dex" ./cmd/dex
	popd >/dev/null || die
}

src_test() {
	COMFYSSO_DEX_BIN="${S}/comfysso-dex" ego test -count=1 ./...
}

src_install() {
	dobin comfysso comfysso-dex
	einstalldocs
	dodoc -r docs
	docinto examples
	dodoc deploy/Caddyfile.example
	docompress -x "/usr/share/doc/${PF}/examples"
	keepdir /var/lib/comfysso
	fowners comfysso:comfysso /var/lib/comfysso
	fperms 0700 /var/lib/comfysso
	sed 's|/usr/local/bin/|/usr/bin/|g' deploy/openrc/comfysso > "${T}/comfysso.initd" || die
	newinitd "${T}/comfysso.initd" comfysso
	sed 's|/usr/local/bin/|/usr/bin/|g' deploy/systemd/comfysso.service > "${T}/comfysso.service" || die
	systemd_dounit "${T}/comfysso.service"
	insinto /etc/logrotate.d
	newins deploy/logrotate/comfysso comfysso
	docinto .
	newdoc "${DEX_S}/LICENSE" DEX-LICENSE
}

pkg_postinst() {
	elog "Hosting guide: /usr/share/doc/${PF}/docs/deployment.md"
	elog "https://github.com/airencracken/comfysso/blob/v${PV}/docs/deployment.md"
	elog "The service listens on 127.0.0.1:5556 and keeps data in /var/lib/comfysso."
}
