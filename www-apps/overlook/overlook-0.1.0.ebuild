# Copyright 2026 Marcus J. Hildum
# SPDX-License-Identifier: AGPL-3.0-or-later

EAPI=8

inherit go-module systemd

DESCRIPTION="Self-hosted personal start page with customizable widgets"
HOMEPAGE="https://github.com/airencracken/overlook"
SRC_URI="
	https://github.com/airencracken/overlook/releases/download/v${PV}/${PN}_${PV}_source.tar.gz
	https://github.com/airencracken/comfyware/releases/download/${P}/${P}-deps.tar.xz
"
S="${WORKDIR}/${PN}_${PV}_source"

LICENSE="AGPL-3+ Apache-2.0 0BSD BSD BSD-2 MIT public-domain"
SLOT="0"
KEYWORDS="~amd64 ~arm64"
IUSE="test"
RESTRICT="!test? ( test )"
DOCS=( README.md )

RDEPEND="
	acct-group/overlook
	acct-user/overlook
	app-admin/logrotate
	app-misc/ca-certificates
"
BDEPEND+="
	>=dev-lang/go-1.26.11
	acct-group/overlook
	acct-user/overlook
"

src_configure() {
	go-module_src_configure
}

src_compile() {
	CGO_ENABLED=0 ego build -trimpath -ldflags "-X main.version=${PV}" -o overlook ./cmd/overlook
}

src_test() {
	ego test -count=1 ./...
}

src_install() {
	dobin overlook
	einstalldocs
	dodoc -r docs
	if [[ -f docs/overlook.1 ]]; then
		doman docs/overlook.1
	fi
	docinto examples
	dodoc deploy/caddy/Caddyfile
	docompress -x "/usr/share/doc/${PF}/examples"
	keepdir /var/lib/overlook
	fowners overlook:overlook /var/lib/overlook
	fperms 0700 /var/lib/overlook
	sed 's|/usr/local/bin/|/usr/bin/|g' deploy/openrc/overlook > "${T}/overlook.initd" || die
	newinitd "${T}/overlook.initd" overlook
	sed 's|/usr/local/bin/|/usr/bin/|g' deploy/systemd/overlook.service > "${T}/overlook.service" || die
	systemd_dounit "${T}/overlook.service"
	insinto /etc/logrotate.d
	newins deploy/logrotate/overlook overlook
	newconfd deploy/openrc/overlook.conf overlook
	fperms 0600 /etc/conf.d/overlook
	insinto /etc/overlook
	newins deploy/systemd/overlook.env overlook.env
	fperms 0600 /etc/overlook/overlook.env
}

pkg_postinst() {
	elog "Hosting guide: /usr/share/doc/${PF}/docs/deployment.md"
	elog "https://github.com/airencracken/overlook/blob/v${PV}/docs/deployment.md"
	elog "The service listens on 127.0.0.1:8086 and keeps data in /var/lib/overlook."
}
