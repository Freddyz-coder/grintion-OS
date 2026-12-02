# Grintion-OS build system
# Philosophy: MISS (Minimalist, Independent, Secure, Stable)

SHELL := /bin/bash
.SHELLFLAGS := -Eeuo pipefail -c
.DEFAULT_GOAL := help

VERSION := $(shell cat VERSION)
ISO := output/grintion-os-x86_64.iso

.PHONY: all help tools kernel install-initramfs rootfs rootfs-pinned iso iso-pinned check test test-garb \
        test-boot test-display test-network test-install test-install-uefi test-persist audit-release \
        test-all packages clean distclean release \
        sign-release verify-release check-upstream

all: iso

help:
	@echo "Grintion-OS $(VERSION) build system"
	@echo ""
	@echo "Targets:"
	@echo "  make tools             verify/rebuild the pinned build tools"
	@echo "  make kernel            build the pinned vanilla Linux kernel and modules"
	@echo "  make install-initramfs build the tiny installed-system initramfs"
	@echo "  make rootfs            assemble the live rootfs and live initramfs"
	@echo "  make rootfs-pinned     build the rootfs in a dated Arch Linux Archive container"
	@echo "  make iso               build output/grintion-os-x86_64.iso (default)"
	@echo "  make iso-pinned        build the ISO with the dated Arch snapshot rootfs"
	@echo "  make check             static checks, shellcheck, Python tests, package tests"
	@echo "  make check-upstream    report newer 6.12.x kernels available upstream"
	@echo "  make test              alias for check"
	@echo "  make test-garb         package-manager integration tests"
	@echo "  make test-boot         boot the ISO in QEMU (BIOS + UEFI)"
	@echo "  make test-display      check the live ISO renders on the framebuffer"
	@echo "  make test-network      boot with e1000, e1000e, virtio-net, rtl8139 and pcnet"
	@echo "  make test-install      install to a QEMU disk and reboot from it"
	@echo "  make test-install-uefi install under UEFI/OVMF and reboot from it"
	@echo "  make test-persist      create encrypted persistence, reboot and verify it"
	@echo "  make audit-release     independently audit the built ISO and its initramfs"  @echo "  make test-all          check + BIOS/UEFI boot/install + display + network + persistence + release audit"
	@echo "  make packages          build the local demo repository"
	@echo "  make clean             remove build/work and generated output"
	@echo "  make distclean         also remove downloaded sources and caches"
	@echo "  make release           check, build the ISO and print checksums"
	@echo "  make sign-release      sign output/SHA256SUMS with GRINTION_RELEASE_KEY"
	@echo "  make verify-release    verify the checksum and detached signature"

tools:
	@./build/build-tools.sh

kernel: tools
	@./build/kernel.sh

install-initramfs:
	@./build/make-install-initramfs.sh

rootfs: tools kernel install-initramfs
	@./build/make-rootfs.sh

# Reproducible path: the host userland is replaced by packages from the dated
# Arch Linux Archive snapshot in config/arch-snapshot.
rootfs-pinned: tools kernel install-initramfs
	@./build/container-rootfs.sh

iso: tools kernel install-initramfs rootfs
	@./build/build-iso.sh

# Release path: the live userland comes from the pinned ALA snapshot rather
# than from whatever the build host has installed.
iso-pinned: tools kernel install-initramfs rootfs-pinned
	@./build/build-iso.sh

check:
	@./build/check.sh

check-upstream:
	@./build/check-upstream.sh

test: check

test-garb: check
	@python3 -m pytest -q tests/test_garb.py

test-boot: iso
	@./build/test-boot.sh

test-display: iso
	@python3 tests/display_test.py --iso $(ISO)

test-network: iso
	@./build/test-network.sh

test-install: iso
	@./build/test-install.sh

test-install-uefi: iso
	@./build/test-install.sh --uefi

test-persist: iso
	@python3 tests/persist_test.py --iso $(ISO)

audit-release:
	@test -f $(ISO) || { echo "ISO missing: run make iso" >&2; exit 1; }
	@./bin/release-audit artifact $(ISO) --expected-version $(VERSION)

test-all: check test-boot test-install test-install-uefi test-display test-network test-persist audit-release

packages:
	@./bin/garb repo-build packages output/packages
	@./bin/garb repo-index output/packages

clean:
	@echo ">> removing build/work and generated output"
	@rm -rf build/work output dist
	@echo "[+] clean"

distclean: clean
	@echo ">> removing downloaded sources and caches"
	@rm -rf build/cache
	@echo "[+] distclean"

release: check iso
	@echo ""
	@echo "Artifacts:"
	@ls -lh $(ISO) $(ISO).sha256 output/BUILD-INFO
	@echo ""
	@echo "Tag and publish with:"
	@echo "  git tag -a v$(VERSION) -m 'Grintion-OS $(VERSION)'"
	@echo "  git push origin main v$(VERSION)"
	@echo "  gh release create v$(VERSION) $(ISO) $(ISO).sha256 output/BUILD-INFO"

sign-release:
	@./build/sign-release.sh

verify-release:
	@VERIFY_BIN=$$( [ -x ./bin/release-verify ] && echo ./bin/release-verify || echo ./bin/grintion-release-verify ); \
	    $$VERIFY_BIN $(ISO) --sha256-file output/SHA256SUMS \
	    $${GRINTION_RELEASE_PUBKEY:+--key "$$GRINTION_RELEASE_PUBKEY"} --require-signature
