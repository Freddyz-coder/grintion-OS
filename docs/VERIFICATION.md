# Verification

This document records what was actually executed for Grintion-OS 0.24.1,
0.24.0, 0.23.2, 0.23.1, 0.23.0, 0.22.3, 0.22.2, 0.22.1, 0.22.0, 0.21.0, 0.20.0,
0.19.0, 0.18.0, 0.17.1, 0.17.0, 0.16.1, 0.16.0, 0.14.3, 0.14.2, 0.14.1,
0.14.0,
0.13.1, 0.13.0, 0.12.1, 0.12.0 and the earlier work. It does not claim
coverage of hardware or configurations that were not tested.

## 0.24.1 performance and package-download patch (2026-12-02)

0.24.1 is a performance and network patch on the 0.24.0 tree. `grintion-shield`
now resumes its auth-log scan from a saved inode and byte offset instead of
rereading the whole log every 30 seconds; package downloads prefer IPv4 because
the pinned Arch Linux Archive host stalled on IPv6 while IPv4 served the same
packages; and the Wi-Fi service disables driver power saving, which throttled
sustained transfers. The detailed changes are in [CHANGELOG.md](../CHANGELOG.md).

The ISO was built from source commit `5253489` with the host-rootfs path and
the staged Arch AppArmor parser (`GRINTION_APPARMOR_ROOT`). The pinned
`make iso-pinned` path was not used for this release.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,938,496 bytes (146 MiB) |
| SHA-256 | `b950155116d06733327343ba39a229340572ef05ff9dec16710f84f55aef855b` |
| `BUILD-INFO` source commit | `5253489` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,549,848 bytes, SHA-256 `8edee234f75e73ca38a45b5dec9ef877e204ea6531371987dc8a236cdf06bef4`; `/etc/grintion/version` = `0.24.1`; 9,562 entries |
| Installed initramfs | 5,979,492 bytes, SHA-256 `c2c2cedc06a76f9f27c521179b3228bb3eb69de29791ea7f93d67c4a97b4820a` |
| Limine entries | `Grintion-OS 0.24.1 (live, RAM)` and `Grintion-OS 0.24.1 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `./build/check.sh` | **359 passed**, 0 failures; shell syntax, shellcheck, Python compilation, documentation links, executable bits, tracked-binary hashes, host inputs and staged-rootfs checks passed |
| `python3 -m pytest tests/ -q` | **359 passed** (run through the gate) |
| ISO checksum | `sha256sum -c grintion-os-x86_64.iso.sha256` passed from `output/` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit `5253489`, kernel and initramfs hashes, 0.24.1 boot entries, 9,562 initramfs entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence path verified |
| BIOS live boot | Passed on the final ISO: `6.12.114-grintion`, DHCP `10.0.2.15`, network service, `LIVE`, `FIREWALL_OK`, AppArmor profiles in enforce mode, `SUDO_OK`, `DOCTOR_RC=0`, `AUDIT_RC=0`, `FBCON_OK` and clean `poweroff` |
| UEFI live boot | The same live-boot test passed with OVMF and `e1000` |
| Shield incremental scan in the live guest | 100 MB auth log: **1.627 s** first scan and **0.113 s** second scan; saved `offset` = `104857600` |
| Guest boot | 8.30 s `/proc/uptime` at the prompt; 37.90 s QEMU wall time, most of it SeaBIOS reading the 135 MB initramfs |
| IPv4 preference | `/etc/gai.conf` active line `precedence ::ffff:0:0/96 100` present in the guest |
| Wi-Fi power save | `power_save off` present in `/etc/sv/wpa_supplicant/run` (line 71); not exercised on real Wi-Fi hardware |
| BIOS/UEFI installer / installed reboot | **Not rerun** for 0.24.1. `make test-install` and `make test-install-uefi` remain the gates; the 0.23.2 results are historical |
| Desktop package transactions | **Not rerun** end-to-end against live Arch mirrors. The measured archive ceiling (about 3.6 MB/s on one IPv4 stream, about 5 MB/s across 10 parallel streams) is a server-side limit |
| Wi-Fi throughput | **Not measured** on real hardware. QEMU has no wireless device; the power-save change is covered by the service test, not a throughput test |
| Pinned rootfs (`make iso-pinned`) | Not used for this release; the host-rootfs path was used with the staged AppArmor parser |
| Bare-metal installation / reboot | Not performed |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

The live image still ships no Wi-Fi firmware and no `regulatory.db`; cards that
need firmware cannot associate until `grintion-driver-select` installs it,
which needs network access. That limitation is unchanged from 0.24.0.

No release signing key was available, so the release is unsigned; verify the
SHA-256 before use.

## 0.23.2 audit remediation and release safety (2026-11-30)

0.23.2 implements the Phase 0 safety fixes and localized correctness fixes
from the repository audit. The installer refuses `--keep-home`/`--encrypt-home`
combinations that would destroy an existing home, validates encryption and
layout arguments before partitioning, and marks the normal recovery entry;
desktop uninstall protects base packages and a shared display manager;
`grintion-config user add` creates a complete account; the DNS leak test no longer reports a pass it did not perform; USB mass-storage blocking is now
enforced by a udev rule and USBGuard policy; and package pins, scanner conditions,
SBOM metadata, saved-network handling, integrity ownership checks, initramfs
applets and boot-health fallback selection are repaired. The detailed changes
are in [CHANGELOG.md](../CHANGELOG.md).

The ISO was built from source commit `3263734` with the host-rootfs path and
the staged Arch AppArmor parser (`GRINTION_APPARMOR_ROOT`). The pinned
`make iso-pinned` path was not used for this release.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,936,448 bytes (146 MiB) |
| SHA-256 | `399484fce4e2157e65ca4a439b4a8bdf7b20760f70d4247f130ee216a3ab3878` |
| `BUILD-INFO` source commit | `3263734` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,548,900 bytes, SHA-256 `c4b07ded665215fb9f0c2dae2797051c622625a3770641f30fb37e758eb0d69b`; `/etc/grintion/version` = `0.23.2`; 9,559 entries |
| Installed initramfs | 5,979,492 bytes, SHA-256 `c2c2cedc06a76f9f27c521179b3228bb3eb69de29791ea7f93d67c4a97b4820a` |
| Limine entries | `Grintion-OS 0.23.2 (live, RAM)` and `Grintion-OS 0.23.2 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `./build/check.sh` | **336 passed**, 0 failures; shell syntax, shellcheck, Python compilation, documentation links, executable bits, tracked-binary hashes, host inputs and staged-rootfs checks passed |
| `python3 -m pytest tests/ -q` | **336 passed** |
| ISO checksum | `sha256sum -c grintion-os-x86_64.iso.sha256` passed from `output/` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit `3263734`, kernel and initramfs hashes, 0.23.2 boot entries, 9,559 initramfs entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence path verified |
| BIOS live boot | Passed on the final ISO: `6.12.114-grintion`, DHCP `10.0.2.15`, network service, `LIVE`, `FIREWALL_OK`, AppArmor profiles in enforce mode, `SUDO_OK`, `DOCTOR_RC=0`, `AUDIT_RC=0`, `FBCON_OK` and clean `poweroff` |
| UEFI live boot | The same test passed with OVMF and `e1000` |
| BIOS installer / installed reboot | Passed on the final ISO: install completed, the target booted from disk, login, DHCP `10.0.2.15`, `INSTALLED`, yescrypt shadow entry, seatd socket, udev control and `sudo` |
| UEFI installer / installed reboot | The same test passed with OVMF and the installed disk |
| Desktop package transactions | Not rerun end-to-end against live Arch mirrors. Desktop uninstall protection, account creation and boot-health fallback are covered by `tests/test_audit_fixes.py`; the existing QEMU desktop profiles remain historical |
| Pinned rootfs (`make iso-pinned`) | Not used for this release; the host-rootfs path was used with the staged AppArmor parser |
| Bare-metal installation / reboot | Not performed |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

No release signing key was available, so the release is unsigned; verify the
SHA-256 before use.

## 0.24.0 audit completion and signed inputs (2026-12-02)

0.24.0 completes Phases 3–10 of the repository audit. USB mass-storage
blocking is enforced by a udev rule and a USBGuard policy that deauthorizes
connected storage; the kernel archive is verified against kernel.org's signed
`sha256sums.asc` with a pinned autosigner key and fingerprint; pacman sync
databases are pinned by SHA-256; package archive provenance is recorded in
`garb` journals and generations; installed systems no longer retain a public
fallback resolver; the serial console is opt-in through `--serial`; and the
unused `--recovery-partition`/`--recovery-size` installer options are gone.
Phase 3 makes package management stage and verify every archive before the
first commit, enforce pins and holds through dependencies and upgrades,
validate cached indexes on every load, and restore package content only from
archives matching a generation's recorded digest. Phase 4 makes desktop
account/PAM provisioning, profile parsing, watchdog backend selection,
pacman-lock checks, `/run` setup and pointer detection target-root aware.
Phase 5 updates the package, recovery, install, handbook, roadmap, changelog
and verification text and makes the static gate discover every test module.
The detailed changes are in [CHANGELOG.md](../CHANGELOG.md).

The ISO was built from source commit `5acd535` with the host-rootfs path and
the staged Arch AppArmor parser (`GRINTION_APPARMOR_ROOT`). The pinned
`make iso-pinned` path was not used for this release.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,952,832 bytes (146 MiB) |
| SHA-256 | `4960f3a9275bfef868b83608038cab4f8e08bc5fe5d9163afd0a2c338d6e5688` |
| `BUILD-INFO` source commit | `5acd535` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,564,538 bytes, SHA-256 `70e412f0d51398c2bc6857935ae9db36bbf5e04c03ad7ad650685b9b31cce58a`; `/etc/grintion/version` = `0.24.0`; 9,561 entries |
| Installed initramfs | 5,979,492 bytes, SHA-256 `c2c2cedc06a76f9f27c521179b3228bb3eb69de29791ea7f93d67c4a97b4820a` |
| Limine entries | `Grintion-OS 0.24.0 (live, RAM)` and `Grintion-OS 0.24.0 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `./build/check.sh` | **354 passed**, 0 failures; shell syntax, shellcheck, Python compilation, documentation links, executable bits, tracked-binary hashes, host inputs and staged-rootfs checks passed |
| `python3 -m pytest tests/ -q` | **354 passed** (run through the gate) |
| ISO checksum | `sha256sum -c grintion-os-x86_64.iso.sha256` passed from `output/` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit `5acd535`, kernel and initramfs hashes, 0.24.0 boot entries, 9,561 initramfs entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence path verified |
| BIOS live boot | Passed on the final ISO: `6.12.114-grintion`, DHCP `10.0.2.15`, network service, `LIVE`, `FIREWALL_OK`, AppArmor profiles in enforce mode, `SUDO_OK`, `DOCTOR_RC=0`, `AUDIT_RC=0`, `FBCON_OK` and clean `poweroff` |
| UEFI live boot | The same live-boot test passed with OVMF and `e1000` |
| BIOS/UEFI installer / installed reboot | **Not rerun** for 0.24.0. `make test-install` and `make test-install-uefi` remain the gates; the 0.23.2 results are historical |
| Focused Phase 3/4/5 tests | **83 passed** in `tests/test_audit_phase3.py`, `tests/test_audit_phase4.py` and `tests/test_system_tools.py`; the full gate also runs every discovered `tests/test_*.py` module |
| Desktop package transactions | **Not rerun** end-to-end against live Arch mirrors. Desktop uninstall protection, account creation and boot-health fallback are covered by `tests/test_audit_fixes.py`; the existing QEMU desktop profiles remain historical |
| Display / network-specific QEMU gates | **Not rerun**; the live-boot test covered the serial console, DHCP and firewall state only |
| Pins/holds/rollback | Exercised with a signed local repository: dependency pin rejection, hold rejection, `--ignore-pins` upgrade override, exact cached-archive restoration, and refusal when the old archive is unavailable |
| Target-root desktop | Exercised by sourcing the helper with `GRINTION_DESKTOP_LIB_ONLY=1`: profiles are parsed without execution, and passwd/shadow/group/gshadow plus home ownership are written in the target root |
| Root-aware locks | Exercised with a fake `/proc`: a pacman targeting another root leaves this root's `db.lck` stale; a pacman targeting this root preserves it in both `selfheal` and `doctor` |
| Pointer DMI guard | Exercised with QEMU, bare-metal Dell, Microsoft Surface and Hyper-V-shaped DMI fixtures; only a positive VM signature permits the absolute-tablet rule |
| Serial console | Installed entries carry `grintion.serial=1` only with `--serial`; without it they expose `console=tty0` only. The getty uses the normal PAM login stack. The live ISO keeps its serial console for the automated QEMU tests |
| USB enforcement | `grintion-usb block-data` writes a udev rule and USBGuard mass-storage policy, deauthorizes connected storage, and reports enforcement only when both policies and the device state agree. Covered by `tests/test_phase8_security_hardening.py` |
| Audit completion regressions | `tests/test_audit_completion.py` checks package provenance recording, generated audit-rule parity, signed kernel/database pins, public-DNS fallback removal and serial opt-in |
| Release audit scope | `grintion-release-audit artifact` remains a structural artifact check, not a behavioral security test; the behavior evidence above comes from the test gate |
| Pinned rootfs (`make iso-pinned`) | Not used for this release; the host-rootfs path was used with the staged AppArmor parser |
| Bare-metal installation / reboot | Not performed |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

No release signing key was available, so the release is unsigned; verify the
SHA-256 before use.

## 0.23.1 desktop-install lock, sync and session fixes (2026-11-28)

0.23.1 fixes installing a desktop (KDE, LXQt, Sway, XFCE or i3) from the live
RAM session and from an installed system. The failure surfaced as
`desktop: <name> (NOT installed)` at the end of `grintion-install`, and the
suggested `sudo grintion-desktop install <name>` failed the same way.
`grintion-desktop` now identifies a running `pacman` by the root it targets,
so a transaction for another root cannot keep this root's `db.lck` in place;
it waits for a transaction that really holds the lock, falls back to the sync
databases shipped in the image when `pacman -Sy` cannot reach the mirror,
treats the package-mirror preflight as advisory, and verifies the session
command the greeter launches. `grintion-install` offers LXQt in the guided
wizard and prints the failing `/var/log/grintion-desktop.log` lines when the
pre-install does not finish.

The final ISO was built from source commit `8d9227c` with the host-rootfs path
and the staged Arch AppArmor parser (`GRINTION_APPARMOR_ROOT`). The pinned
`make iso-pinned` path was not used for this release; the 0.23.0 attempt was
blocked by `archive.archlinux.org` timeouts and the same host was used here.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,922,112 bytes (146 MiB) |
| SHA-256 | `012d77b7e2c0b0f38a02886994d215ec1bba56cbb826ddd1c255988e2408f637` |
| `BUILD-INFO` source commit | `8d9227c` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,533,430 bytes, SHA-256 `868f478e8cde29bbaf772af14443f42268bf4da8fbbb8440a4b12a95bf3dbf18`; `/etc/grintion/version` = `0.23.1`; 9,559 entries |
| Installed initramfs | 5,978,687 bytes, SHA-256 `af009881e75c7b8ce882ab540046a9ede1dae23e2565085cc6a5c2ba1d2d54f3` |
| Limine entries | `Grintion-OS 0.23.1 (live, RAM)` and `Grintion-OS 0.23.1 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `./build/check.sh` | **307 passed**, 0 failures; shell syntax, shellcheck, Python compilation, documentation links, executable bits, tracked-binary hashes, host inputs and staged-rootfs checks passed |
| `python3 -m pytest tests/ -q` | **313 passed** |
| `tests/test_system_tools.py` | Covers the root-aware lock handling, the lock-wait deadline, the `pacman -Sy` fallback, the advisory preflight, the verified session commands and the guided-wizard LXQt option |
| ISO checksum | The artifact audit matched `grintion-os-x86_64.iso.sha256` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit `8d9227c`, kernel and initramfs hashes, 0.23.1 boot entries, 9,559 initramfs entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence path verified |
| BIOS live boot | Passed on the final ISO: `6.12.114-grintion`, DHCP `10.0.2.15`, network service, `LIVE`, `FIREWALL_OK`, AppArmor profiles in enforce mode, `SUDO_OK`, `DOCTOR_RC=0`, `AUDIT_RC=0`, `FBCON_OK` and clean `poweroff` |
| UEFI live boot | The same test passed with OVMF and `e1000` |
| BIOS installer / installed reboot | Passed on the final ISO: install completed, the target booted from disk, login, DHCP `10.0.2.15`, `INSTALLED`, yescrypt shadow entry, seatd socket and `sudo` |
| UEFI installer / installed reboot | The same test passed with OVMF and the installed disk |
| Updated `grintion-desktop` against the real 0.23.0 rootfs | `lxqt`, `sway`, `kde`, `xfce` and `i3` all returned 0 with a stub package manager. A lock held by a pacman targeting another root was cleared; a lock held by a pacman targeting this root was preserved and reported after the wait |
| Desktop pre-install (live Arch mirrors) | Not run end-to-end: `archive.archlinux.org` transferred at roughly 10 KiB/s in the build sandbox, so a multi-gigabyte transaction was not completed |
| Pinned rootfs (`make iso-pinned`) | Not used for this release; the host-rootfs path was used with the staged AppArmor parser |
| Bare-metal installation / reboot | Not performed |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

## 0.23.0 privacy and anti-forensic defaults (2026-11-27)

0.23.0 broadens the privacy defaults beyond MAC randomization. Vim's viminfo
and swap files, shell history and the history files of Python (3.13+), Node,
SQLite, psql, mysql, redis-cli and gdb live in one per-user tmpfs directory and
fail closed when `/dev/shm` is not tmpfs. DHCP stops advertising the hostname,
IPv6 uses RFC 7217 stable-privacy interface identifiers, and wpa_supplicant no
longer writes SSIDs to its service log. `grintion-security-report` includes a
read-only `privacy-defaults` check.

The final ISO was built from source commit `8efb838` with the host-rootfs path
and the staged Arch AppArmor parser (`GRINTION_APPARMOR_ROOT`). The pinned
`make iso-pinned` path was attempted first but `archive.archlinux.org` timed out
from both the host and the container; the build-system fixes for the shipped
`Containerfile` and the ALA mirrorlist remain in this release.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,928,256 bytes (146 MiB) |
| SHA-256 | `34e8ded0b65adb5c8807568bcc07dfea8a9480bd97016a24dd236b2f388042f7` |
| `BUILD-INFO` source commit | `8efb838` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,538,765 bytes, SHA-256 `3b1e8e5879df7d40fcace0540d40a3a78b2a65b759155c0b062e37e1054192b1`; `/etc/grintion/version` = `0.23.0`; 9,559 entries |
| Installed initramfs | 5,978,687 bytes, SHA-256 `af009881e75c7b8ce882ab540046a9ede1dae23e2565085cc6a5c2ba1d2d54f3` |
| Limine entries | `Grintion-OS 0.23.0 (live, RAM)` and `Grintion-OS 0.23.0 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `./build/check.sh` | **305 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits, provenance and staged-rootfs checks passed |
| `tests/test_privacy_defaults.py` | **14 passed**; RAM shell/tool/Vim state, fail-closed disk override, MAC policy, Wi-Fi config, DHCP hostname, IPv6 identifiers and ICMP narrowing |
| ISO checksum | The artifact audit matched `grintion-os-x86_64.iso.sha256` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit `8efb838`, kernel and initramfs hashes, 0.23.0 boot entries, 9,559 initramfs entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence path verified |
| BIOS live boot | Passed on the final ISO: `6.12.114-grintion`, DHCP `10.0.2.15`, `SUDO_OK`, `DOCTOR_RC=0`, `AUDIT_RC=0`, `FBCON_OK`, clean `poweroff` |
| UEFI live boot | Passed on the final ISO with OVMF and `e1000` |
| BIOS installer / installed reboot | Passed on the final ISO: install completed, the target booted from disk, login, DHCP, `INSTALLED`, yescrypt shadow entry and `sudo id` succeeded |
| UEFI installer / installed reboot | Not run for 0.23.0; the live UEFI boot passed and the 0.22.3 UEFI installer result remains historical |
| Pinned rootfs (`make iso-pinned`) | Not completed: `archive.archlinux.org` timed out; the host-rootfs path was used with the staged AppArmor parser |
| Bare-metal installation / reboot | Not performed |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

## 0.22.3 console hygiene, pacman lock/download recovery, and LUKS2/custom-partition fixes (2026-11-26)

0.22.3 resolves the issues reported in `ProblemsWhenInstalling.txt`:
`etc/sv/agetty-tty1/run` resets `tty1` line discipline and clears early
boot output on first start while stage-2 services log to `/var/log/` instead
of writing to `/dev/console`, `etc/runit/1` passes `-e` to `sysctl -p`,
`grintion-pkg-progress` tracks pacman 7 `download-*` subdirectories and
`/var/lib/pacman/sync` growth and clears stale `db.lck` locks on stall or
retry, `grintion-verify-install` inspects zstd-compressed LUKS2 initramfs
images, `init/install-init` parses BusyBox `blkid` `TYPE="..."` output, and
`grintion-install` validates custom partitions before formatting.
The final ISO was built from release commit `582a7a5`.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,797,184 bytes (146 MiB) |
| SHA-256 | `fd155f4a52b790367bf7a91e24de211b219f8bcbbce9fe2ee12c2bbca57b7b33` |
| `BUILD-INFO` source commit | `582a7a5` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,409,178 bytes, SHA-256 `34d8ba24c22449cd2d16b42d77054c1b637ce254bbf4c305737489e7f9b70b00`; `/etc/grintion/version` = `0.22.3`; 9,557 entries |
| Installed initramfs | 5,978,687 bytes, SHA-256 `af009881e75c7b8ce882ab540046a9ede1dae23e2565085cc6a5c2ba1d2d54f3` |
| Limine entries | `Grintion-OS 0.22.3 (live, RAM)` and `Grintion-OS 0.22.3 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `./build/check.sh` | **291 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits, provenance and staged-rootfs checks passed |
| Live rootfs | Built with the staged Arch AppArmor parser (`GRINTION_APPARMOR_ROOT`); 0.22.3 identity, 9,557 entries, 130 MiB live initramfs |
| ISO checksum | The artifact audit matched `grintion-os-x86_64.iso.sha256` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit `582a7a5`, kernel and initramfs hashes, 0.22.3 boot entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence path verified |
| BIOS live boot | Passed: root shell, `6.12.114-grintion`, DHCP `10.0.2.15`, network service, `LIVE`, nftables input chain, six loaded AppArmor profiles, sudo, `DOCTOR_RC=0`, `AUDIT_RC=0`, framebuffer console and clean `poweroff` |
| UEFI live boot | The same test passed with OVMF |
| Display framebuffer (`tests/display_test.py`) | Passed: `1280x800`, 36,382 non-black pixels on `/dev/tty1` |
| BIOS installer / installed reboot | Passed on the final ISO: the installer completed, the target booted from its disk, login, DHCP, `INSTALLED`, yescrypt shadow entry, sudo, seatd, udev and installed-system verification |
| UEFI installer / installed reboot | The same test passed with OVMF and the installed disk |
| Btrfs + LUKS2 install + `tty1` probe | Passed on the final ISO (`--no-auto-drivers`): `self-test: passed` (`[ ok ] LUKS2 initramfs`), LUKS2 unlock, clean `tty1` screen with zero leaked sysctl/boot diagnostics, `ferhinand login: sudoferhinand` on the prompt line, and clean `poweroff` |
| Encrypted persistence (`tests/persist_test.py`) | Passed across 3 boots (LUKS2 `GRINTION_PERSIST` format, unlock, marker survival) |
| Desktop pre-install (`kde`) | Not run end-to-end against live Arch mirrors in QEMU (sandbox has no network). `download-*` subdir tracking, stale `db.lck` cleanup, and path normalization are covered by `tests/test_progress.py` and `tests/test_system_tools.py` |
| Bare-metal installation / reboot | Not performed; the host cannot be repartitioned without destroying its working disk |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

---

## 0.22.2 display-manager session and desktop download repair (2026-11-26)

0.22.2 fixes installing a desktop from the live image or from a booted system.
`grintion-desktop` now writes SDDM's Wayland session configuration before it
enables `display-manager`, enables seatd first, and restarts a display manager
that is already running once the install succeeds, so KDE Plasma and the other
profiles no longer require a manual reboot. The installer leaves the
display-manager link disabled when the desktop pre-install failed, and every
chroot gets a nameserver from the live resolver or `/etc/resolv.conf.head`.
The final ISO was built from release commit `7d27a1e`.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,918,016 bytes (146 MiB) |
| SHA-256 | `5499822f0c067997b1aa7e494988cbfaf885b7eb097ecd906c1be657bd1ad896` |
| `BUILD-INFO` source commit | `7d27a1e` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,530,063 bytes, SHA-256 `07f1fccf3cc9e188364b9a3d669dea66957850d1d2471411c5d0079a4e861f10`; `/etc/grintion/version` = `0.22.2`; 9,557 entries |
| Installed initramfs | 5,979,328 bytes, SHA-256 `d933e12f2a74ca90a25a093cfd1e37b9b369d287fc80259b22ed5cd21b7716de` |
| Limine entries | `Grintion-OS 0.22.2 (live, RAM)` and `Grintion-OS 0.22.2 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `./build/check.sh` | **285 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits, provenance and staged-rootfs checks passed |
| Live rootfs | Built with the staged Arch AppArmor parser (`GRINTION_APPARMOR_ROOT`); 0.22.2 identity, 9,557 entries, 129.3 MiB live initramfs |
| ISO checksum | The artifact audit matched `grintion-os-x86_64.iso.sha256` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit `7d27a1e`, kernel and initramfs hashes, 0.22.2 boot entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence path verified |
| BIOS live boot | Passed: root shell, `6.12.114-grintion`, DHCP `10.0.2.15`, network service, `LIVE`, nftables input chain, six loaded AppArmor profiles, sudo, `DOCTOR_RC=0`, `AUDIT_RC=0` and framebuffer console |
| UEFI live boot | The same test passed with OVMF |
| BIOS installer / installed reboot | Passed on the final ISO: the installer completed, the target booted from its disk, login, DHCP, `INSTALLED`, yescrypt shadow entry, sudo, seatd, udev and installed-system verification |
| UEFI installer / installed reboot | The same test passed with OVMF and the installed disk |
| Desktop pre-install | Not run end-to-end in QEMU for this release. The ordering, restart, failed-pre-install gating and resolver fallback are covered by `tests/test_desktop_profiles.py` and code inspection; no graphical KDE session was rendered in a VM |
| Bare-metal installation / reboot | Not performed; the host cannot be repartitioned without destroying its working disk |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

The installer test's final `poweroff -f` is issued as the unprivileged test user
and is denied; the harness closes QEMU after the installed-system assertions
pass. No release signing key was available, so verify the SHA-256 before use.

---

## 0.22.1 package download progress and desktop pre-install repair (2026-11-25)

0.22.1 repairs the shared package progress renderer and the desktop
pre-install path. pacman 7.1.0 reports `%s` as zero for packages resolved from
a sync database, which hid download progress and blinded the no-progress
watchdog; the plan now recovers `%CSIZE%` from the seeded sync databases and
counts bytes actually written. The installer also verifies the target's
display-manager runit link after the chroot desktop pre-install. The final ISO
was built from release commit `ea1bae7`.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,895,488 bytes (146 MiB) |
| SHA-256 | `27ea95410fb3a96ebdbe9732a422f61b536e3c8e10956d6569f64aa3f80c3714` |
| `BUILD-INFO` source commit | `ea1bae7` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,507,761 bytes, SHA-256 `c2e47ff0a885d3ed3cd126c525d36d403be6aa4c1b6be3b07749d15e2d91fc5c`; `/etc/grintion/version` = `0.22.1`; 9,557 entries |
| Installed initramfs | 5,980,658 bytes, SHA-256 `fd2f652234d2249b2e6d68fe061bf2a5ee17d64d86310781cae4c4e223ec1946` |
| Limine entries | `Grintion-OS 0.22.1 (live, RAM)` and `Grintion-OS 0.22.1 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `./build/check.sh` | **281 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits, provenance and staged-rootfs checks passed |
| Live rootfs | Built with the staged Arch AppArmor parser (`GRINTION_APPARMOR_ROOT`); 0.22.1 identity, 9,557 entries, 130 MiB live initramfs |
| ISO checksum | The artifact audit matched `grintion-os-x86_64.iso.sha256` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit `ea1bae7`, kernel and initramfs hashes, 0.22.1 boot entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence path verified |
| BIOS live boot | Passed: root shell, `6.12.114-grintion`, DHCP `10.0.2.15`, network service, `LIVE`, nftables input chain, six loaded AppArmor profiles, sudo, `DOCTOR_RC=0`, `AUDIT_RC=0` and framebuffer console |
| UEFI live boot | The same test passed with OVMF |
| BIOS installer / installed reboot | Passed on the final ISO: the installer completed, the target booted from its disk, login, DHCP, `INSTALLED`, yescrypt shadow entry, sudo, seatd, udev and installed-system verification |
| UEFI installer / installed reboot | The same test passed with OVMF and the installed disk |
| Desktop pre-install | Not run end-to-end in QEMU for this release. `tests/test_progress.py` covers the size recovery and unknown-size paths; the KDE plan against the pinned snapshot measured 1.18 GiB with no unknown sizes; the display-manager link repair is covered by code inspection and the shared desktop-profile tests |
| Bare-metal installation / reboot | Not performed; the host cannot be repartitioned without destroying its working disk |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

The installer test's final `poweroff -f` is issued as the unprivileged test user
and is denied; the harness closes QEMU after the installed-system assertions
pass. No release signing key was available, so verify the SHA-256 before use.

---

## 0.22.0 air-gapped lockdown and VM audio repair (2026-11-25)

0.22.0 adds a supervised network lockdown to the `air-gapped` security
profile and repairs the per-user audio startup path used by graphical VM
sessions. The final ISO was built from release commit `b845757` after the
feature and release-preparation commits.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,907,776 bytes (146 MiB) |
| SHA-256 | `bd95e9dba047aa5941ff26e15693e16e490ca82101158e21eb0f5a127b557a9d` |
| `BUILD-INFO` source commit | `b845757` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,519,246 bytes, SHA-256 `9a4470369a5883b52d5fa025d2e62e79a530b98df7735bd5910eae763106ba43`; `/etc/grintion/version` = `0.22.0`; 9,557 entries |
| Installed initramfs | 5,980,658 bytes, SHA-256 `fd2f652234d2249b2e6d68fe061bf2a5ee17d64d86310781cae4c4e223ec1946` |
| Limine entries | `Grintion-OS 0.22.0 (live, RAM)` and `Grintion-OS 0.22.0 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `./build/check.sh` | **278 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits, provenance and staged-rootfs checks passed |
| ISO checksum | The asset audit matched `grintion-os-x86_64.iso.sha256` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit `b845757`, kernel and initramfs hashes, 0.22.0 boot entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence path verified |
| BIOS live boot | Passed: root shell, `6.12.114-grintion`, DHCP `10.0.2.15`, network service, `LIVE`, nftables input chain, six loaded AppArmor profiles, sudo, `DOCTOR_RC=0`, `AUDIT_RC=0` and framebuffer console |
| UEFI live boot | The same test passed with OVMF |
| BIOS installer / installed reboot | Passed on the final ISO: `Grintion-OS 0.22.0 installed`, reboot from the target disk, login, DHCP, `INSTALLED`, yescrypt shadow entry, sudo, seatd, udev and installed-system verification |
| UEFI installer / installed reboot | The same test passed with OVMF and the installed disk |
| Air-gapped runtime | Not exercised on a live QEMU network. Focused tests cover service startup, live interface verification, radio restoration and rollback with simulated `ip`, `nft`, `sv` and `rfkill` commands |
| VM audio playback | Not rerun end-to-end for 0.22.0. Focused tests cover private-bus startup, PipeWire/Pulse readiness checks, socket handling and default-sink unmute paths; the QEMU host-device path was verified separately |
| Bare-metal installation / reboot | Not performed; the host cannot be repartitioned without destroying its working disk |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

The installer test's final `poweroff -f` is issued as the unprivileged test user
and is denied; the harness closes QEMU after the installed-system assertions
pass. No release signing key was available, so verify the SHA-256 before use.

---

## 0.21.0 installer and package progress UI (2026-11-22)

0.21.0 replaces pacman-style transaction output with the shared Grintion
progress renderer. `grintion-install` adds a target banner, eight numbered
phases and an elapsed-time spinner for the root copy; delegated `garb`
transactions and the desktop pre-install show download size, speed, percentage,
ETA and the active package. The final ISO was built from release commit
`5505167`, after the feature and version changes were committed.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,899,584 bytes (146 MiB) |
| SHA-256 | `3915962405e71959705aa8bc2cf80c561a19f76345bcf99aa172b6b5d757d590` |
| `BUILD-INFO` source commit | `5505167` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,511,618 bytes, SHA-256 `5a2bf799784080c35915cebb1e0072303d76c3c7f6fb0024541f6723bd7e322a`; `/etc/grintion/version` = `0.21.0`; 9,555 entries |
| Installed initramfs | 5,980,658 bytes, SHA-256 `fd2f652234d2249b2e6d68fe061bf2a5ee17d64d86310781cae4c4e223ec1946` |
| Limine entries | `Grintion-OS 0.21.0 (live, RAM)` and `Grintion-OS 0.21.0 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `make check` | **277 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits, provenance and staged-rootfs checks passed |
| Live rootfs | Built with the staged Arch AppArmor parser; 0.21.0 identity, 9,555 entries, 130 MiB live initramfs |
| ISO checksum | `sha256sum -c grintion-os-x86_64.iso.sha256` passed from `output/` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit `5505167`, kernel and initramfs hashes, 0.21.0 boot entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence path verified |
| BIOS installer / installed reboot | Passed on the final ISO: target banner, `[1/8]` through `[8/8]`, spinner completion, `Grintion-OS 0.21.0 installed`, reboot from the target disk, login, DHCP, `INSTALLED`, yescrypt shadow entry, sudo, seatd, udev and installed-system verification |
| UEFI installer / installed reboot | The same test passed with OVMF and the installed disk |
| Bare-metal hardware probe | Performed without disk changes on a Lenovo IdeaPad Flex 5 16ABR8; see below |
| Bare-metal installation / reboot | Not performed; the host cannot be repartitioned without destroying its working disk |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

The installer test's final `poweroff -f` is issued as the unprivileged test user
and is denied; the harness closes QEMU after the installed-system assertions
pass. No release signing key was available, so verify the SHA-256 before use.

### Bare-metal hardware probe

The physical host was probed with the shipped 0.21.0 tools; no partition was
written and the machine was not rebooted. The host is a **Lenovo IdeaPad Flex 5
16ABR8** (`LENOVO 82XY`, BIOS `L7CN26WW`, chassis type 31, AMD Ryzen 7 7730U,
16 logical CPUs, TPM 2.0, MediaTek MT7921 Wi-Fi).

| Probe | Result |
| --- | --- |
| `hcl --json` | `compatible`; Lenovo family `supported`; Wi-Fi, storage, audio, ports, USB and card reader `true`; Ethernet and Thunderbolt `false` on this model |
| `hwinfo --json` | DMI form factor `laptop`, chassis type `31`; UEFI `true`, Secure Boot `disabled` |
| `driver-select --json` | Selected `amd-ucode`, `alsa-ucm-conf` and `linux-firmware`; detected `mt7921e`, `amdgpu`, `ideapad_laptop`, `think_lmi`, `thinkpad_acpi`, `snd_pci_acp6x`, `sdhci_pci` and `nvme` |

This is detection and driver-selection evidence, not a bare-metal boot or
install result. The QEMU installer tests exercise the installation and reboot
path inside the release image. The QEMU probe had no Arch mirror access, so
optional driver packages were skipped; the base install and installed-system
verification passed.

---

## 0.20.0 laptop hardware support (2026-11-21)

0.20.0 adds a DMI-driven laptop vendor matrix for Lenovo, HP, Dell, Acer,
Asus, MSI and Samsung, plus automatic platform, Wi-Fi, storage, audio and port
firmware selection. The ISO was built from source commit `ddce17a`. The host
has no system `apparmor_parser`; the rootfs was assembled with the staged Arch
parser at `build/work/apparmor-root` through `GRINTION_APPARMOR_ROOT`, the
documented fallback in [BUILDING.md](BUILDING.md). The kernel had already built
successfully in the same `make iso` run when the first rootfs attempt stopped,
so the build resumed at `make-rootfs.sh` and `build-iso.sh` instead of
recompiling the kernel.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 152,870,912 bytes (146 MiB) |
| SHA-256 | `4d329fbc74856d21674242286327cb4e15cc8fde11be330ce46658cc04903a63` |
| `BUILD-INFO` source commit | `ddce17a` |
| Kernel | `6.12.114-grintion`, 13,530,112 bytes, SHA-256 `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977` |
| Live initramfs | 135,483,388 bytes, SHA-256 `291543adadd5f10961daebfce11eb03907035e8c163db2fec32236b31c5f8210`; `/etc/grintion/version` = `0.20.0`; 9,552 entries |
| Installed initramfs | 5,980,658 bytes, SHA-256 `fd2f652234d2249b2e6d68fe061bf2a5ee17d64d86310781cae4c4e223ec1946` |
| Limine entries | `Grintion-OS 0.20.0 (live, RAM)` and `Grintion-OS 0.20.0 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `make check` | **270 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits, provenance and staged-rootfs checks passed |
| Kernel configuration | Fragment merged over the pinned 6.12.114 `.config`; **377 options checked** and satisfied |
| ISO checksum | `sha256sum -c grintion-os-x86_64.iso.sha256` passed from `output/` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO` commit, kernel and initramfs hashes, 0.20.0 boot entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177 AppArmor files and the LUKS2 persistence unlock path verified |
| BIOS installer / installed reboot | Passed: `Grintion-OS 0.20.0 installed`, `[ ok ] installed marker`, `[ ok ] installed: amd-ucode`, Limine BIOS stages installed, rebooted from the disk, logged in, obtained DHCP, confirmed `INSTALLED`, yescrypt shadow entry, sudo, seatd, udev and installed-system verification |
| UEFI installer / installed reboot | The same test passed with OVMF and the installed disk |
| Bare-metal hardware probe | Performed without disk changes on a Lenovo IdeaPad Flex 5 16ABR8; see below |
| Bare-metal installation / reboot | Not performed; the host cannot be repartitioned without destroying its working disk |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

The installer test's final `poweroff -f` is issued as the unprivileged test user
and is denied; the harness closes QEMU after the installed-system assertions
pass. No release signing key was available, so verify the SHA-256 before use.

### Bare-metal hardware probe

The physical host was probed with the shipped tools; no partition was written
and the machine was not rebooted. The host is a **Lenovo IdeaPad Flex 5
16ABR8** (`LENOVO 82XY`, BIOS `L7CN26WW`, chassis type 31, AMD Ryzen 7 7730U,
16 logical CPUs, TPM 2.0, MediaTek MT7921 Wi-Fi).

| Probe | Result |
| --- | --- |
| `grintion-hcl --json` | `compatible`; Lenovo family `supported`; Wi-Fi, storage, audio, ports, USB and card reader `true`; Ethernet and Thunderbolt `false` on this model |
| `grintion-hwinfo --json` | DMI form factor `laptop`, chassis type `31`; UEFI `true`, Secure Boot `disabled` |
| `grintion-driver-select --json` | Selected `amd-ucode`, `alsa-ucm-conf` and `linux-firmware`; detected `mt7921e`, `amdgpu`, `ideapad_laptop`, `think_lmi`, `thinkpad_acpi`, `snd_pci_acp6x`, `sdhci_pci` and `nvme` |
| Built module tree | `mt7921e`, `amdgpu`, `ideapad-laptop`, `think-lmi`, `thinkpad_acpi`, `snd-pci-acp6x` and `sdhci-pci` are present; NVMe is built into the kernel |

This is detection and driver-selection evidence, not a bare-metal boot or
install result. The QEMU installer tests exercise the same detection and
firmware-selection path inside the release image.

---

## 0.19.0 encrypted persistence and independent audit (2026-11-16)

0.19.0 makes encrypted live persistence the default and adds an artifact-first
release audit. The ISO was rebuilt from commit `ec3c3ab`. The first
persistence run exposed a test-harness defect: boot 2 waited for a shell prompt
before sending the passphrase. The harness was fixed to unlock before the
prompt, and the full three-boot test was rerun.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 148,439,040 bytes (142 MiB) |
| SHA-256 | `43874b837a1bfafae3661ebfd9476f1d51ea0c5a15f64ef2b9e8b1cf87339aa6` |
| `BUILD-INFO` source commit | `ec3c3ab` |
| Kernel | `6.12.114-grintion`, 13,358,080 bytes, SHA-256 `92565cb16bfa65bde804ebea36bf1f3b5451c70d5c2201e3f6ba5e4f7f858928` |
| Live initramfs | 131,222,137 bytes, SHA-256 `a4881e79a8d3a73844de4bcb13663b165a7a237329c4a8ad84bc19f5b9d65308`; `/etc/grintion/version` = `0.19.0`; generated audit policy is 42 lines |
| Installed initramfs | 5,966,152 bytes, SHA-256 `d18c11b84b8bd2e7542eb447d093337f8ec37eec8c342121de15866793f041fc`; minimal pre-root image with no `/etc/grintion/version`, so the installed root identity comes from the live rootfs |
| Limine entries | `Grintion-OS 0.19.0 (live, RAM)` and `Grintion-OS 0.19.0 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `make check` | **263 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits, provenance and staged-rootfs checks passed |
| `make iso` | Passed; required commands installed, AppArmor profiles parsed, live rootfs and 142 MiB ISO produced |
| ISO checksum | `sha256sum -c grintion-os-x86_64.iso.sha256` passed from `output/` |
| `bin/release-audit artifact` | **38 ok, 0 warn, 0 fail, 1 info**; checksum, `BUILD-INFO`, boot entries, set-ID allowlist, SSH keys, system binaries, audit rules, persistence unlock and AppArmor profiles verified |
| BIOS live boot | `tests/boot_test.py` passed with `e1000`/`pc`: root prompt, kernel release, DHCP, network service, live marker, firewall, AppArmor, auditd, sudo, `grintion-doctor` (`DOCTOR_RC=0`), framebuffer console, runtime audit (`AUDIT_RC=0`) and `poweroff` |
| UEFI live boot | The same test passed with OVMF: `DOCTOR_RC=0`, `AUDIT_RC=0`, framebuffer console and `poweroff` |
| Encrypted persistence | `tests/persist_test.py` passed across three boots: created a LUKS2 container labelled `GRINTION_PERSIST`; unlocked it at the early-boot prompt; mounted `/run/persist` from `/dev/mapper/grintion-persist` with `nosuid,nodev,noatime`; `/root/persist-marker` survived the next reboot |
| BIOS installer / installed reboot | Passed: `Grintion-OS 0.19.0 installed`, `[ ok ] installed marker`, `[ ok ] installed: amd-ucode`, Limine BIOS stages installed, rebooted from the disk, logged in, obtained DHCP, confirmed `INSTALLED`, yescrypt shadow entry, sudo, and installed-system verification |
| UEFI installer / installed reboot | The same test passed with OVMF and the installed disk |
| Bare-metal hardware | Not tested; this host cannot be repartitioned without destroying its disk |
| Independent third-party audit | Not performed; `grintion-release-audit` is an automated audit, not external review |

The installer test's final `poweroff -f` is issued as the unprivileged test user
and is denied; the harness closes QEMU after the installed-system assertions
pass. No release signing key was available, so verify the SHA-256 before use.

---

## 0.18.0 security hardening (2026-11-16)

The 0.18.0 release fail-closes early boot, forces kernel lockdown and module
signature enforcement, expands audit coverage, and removes inherited set-ID and
SSH identity from image builds. The ISO was rebuilt from commit `6b76a24`.
Earlier rebuilds in this cycle exposed and fixed three boot defects: the rootfs
shadowed system command names, the audit service checked `auditctl -s` before
kernel auditing was enabled, and `/etc/audit/audit.rules` had not been
regenerated from the expanded `rules.d` policy.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 148,422,656 bytes (142 MiB) |
| SHA-256 | `bd05acd2ae72d628a904f2bc66dd94a99b0c172094eedb2978d4577d04897ff0` |
| `BUILD-INFO` source commit | `6b76a24` |
| Kernel | `6.12.114-grintion`, 13,358,080 bytes, SHA-256 `92565cb16bfa65bde804ebea36bf1f3b5451c70d5c2201e3f6ba5e4f7f858928` |
| Live initramfs | 131,206,137 bytes, SHA-256 `67b9bd5b78ceae9038675849a73901dbcb48b2acb29822b1fa1e657f644def23`; `/etc/grintion/version` = `0.18.0`; generated audit policy is 42 lines |
| Installed initramfs | 5,966,152 bytes, SHA-256 `d18c11b84b8bd2e7542eb447d093337f8ec37eec8c342121de15866793f041fc`; minimal pre-root image with no `/etc/grintion/version`, so the installed root identity comes from the live rootfs |
| Limine entries | `Grintion-OS 0.18.0 (live, RAM)` and `Grintion-OS 0.18.0 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `make check` | **256 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits, provenance and staged-rootfs checks passed |
| `make iso` | Passed; required commands installed, AppArmor profiles parsed, live rootfs and 142 MiB ISO produced |
| ISO checksum | `sha256sum -c grintion-os-x86_64.iso.sha256` passed from `output/` |
| BIOS live boot | `tests/boot_test.py` passed with `e1000`/`pc`: root prompt, kernel release, DHCP, network service, live marker, firewall, AppArmor profiles, sudo, `grintion-doctor` (`DOCTOR_RC=0`), framebuffer console and `poweroff` |
| UEFI live boot | The same test passed with OVMF: `DOCTOR_RC=0`, framebuffer console and `poweroff` |
| System command names | `/usr/bin/{mount,chroot,install,ssh,reset}` are ELF system binaries; the advanced tools are `grintion-{mount,chroot,install,reset,ssh}` wrappers |
| Initramfs `chroot` | `usr/bin/chroot` extracted from the live initramfs is the coreutils ELF binary |
| Kernel lockdown | `output/config-grintion` contains `CONFIG_SECURITY_LOCKDOWN_LSM=y` and `CONFIG_LOCK_DOWN_KERNEL_FORCE_INTEGRITY=y` |
| Boot command lines | The live Limine entry carries `security=apparmor apparmor=1 audit=1 module.sig_enforce=1 lockdown=confidentiality rd.shell=0`; the recovery entry carries `audit=1 module.sig_enforce=1 lockdown=confidentiality`; installer, `limine-deploy` and UKI paths also carry `audit=1` |
| Audit policy | `/etc/audit/audit.rules` is generated from `rules.d`; the live initramfs contains all 42 policy lines, including PAM, sysctl, firewall, USBGuard, package trust/database, namespace and file-handle coverage |
| Set-ID files | The rootfs setuid list exactly matches `config/rootfs.setuid` (12 entries) |
| SSH host keys | No `ssh_host_*` files under `/etc/ssh`; the installer generates them per install |
| Installer / installed reboot | Not rerun for 0.18.0 |
| Bare-metal hardware | Not tested |

---

## 0.17.1 package manager repair (2026-11-15)

The 0.17.1 patch fixes the shared failure behind `garb` and direct pacman
installs. On a fresh 0.17.0 rootfs, direct `pacman -S fastfetch` printed
`database file for 'core' does not exist` and then `target not found`. `garb`
auto-synchronized, but the mirror selector chose
`umea.archive.pkgbuild.com`, which served `core.db` and returned 404 for package
archives. Installing Firefox then exposed unowned library and desktop-data file
conflicts.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 148,103,168 bytes (141 MiB) |
| SHA-256 | `188b30920f0818ee24f8df6cd9e34c6afbc653781ca97c462f4bacae99fa8677` |
| `BUILD-INFO` source commit | `da1f661` |
| Kernel | `6.12.114-grintion`, SHA-256 `cca0f3a402f7cf281a6841663404751dc35b8254f7d4557dd53f4df114e41e91` |
| Live initramfs | 130,894,111 bytes, SHA-256 `4ec917a460c026aab2b8e1a63fdaf31a1eb6fc0c54f3646ed2d588b2fee6f00a`; `/etc/grintion/version` = `0.17.1`; `/etc/issue` reports `Grintion-OS 0.17.1 (x86_64)` |
| Installed initramfs | 5,966,705 bytes, SHA-256 `0b1070ee9e4bf551fabb74a8d75b6f3643fe9ac6896016313d612390c69b289f`; minimal pre-root image with no `/etc/grintion/version`, so the installed root identity comes from the live rootfs |
| Limine entries | `Grintion-OS 0.17.1 (live, RAM)` and `Grintion-OS 0.17.1 (recovery shell)` |
| Sync databases | `core.db` 131,645 bytes, `extra.db` 8,955,316 bytes, `multilib.db` 85,174 bytes; archive hashes match the built rootfs |

### Fix checks

| Check | Result |
| --- | --- |
| `make check` | **250 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits and staged-rootfs checks passed |
| Rootfs build | 0.17.1 assembled with `core.db`, `extra.db` and `multilib.db`; 440 shared-library files completed; 165 packages seeded; 249 unowned udev files removed |
| Sync databases | `/var/lib/pacman/sync/{core,extra,multilib}.db` present from the pinned `2026/11/01` snapshot |
| ISO checksum | `sha256sum -c grintion-os-x86_64.iso.sha256` passed from `output/` |
| ISO contents | Extracted artifact records `git_commit=da1f661`, both Limine entries report 0.17.1, and the embedded `initramfs.img` hash matches `output/initramfs.img` |
| Initramfs identity | `/etc/grintion/version` = `0.17.1`; `/etc/os-release` reports `Grintion-OS 0.17.1` |
| Direct pacman, no `-Sy` | `pacman -S --noconfirm firefox` installed 166 packages; GTK input-method hook succeeded; `firefox --version` returned `Mozilla Firefox 159.0` |
| Direct pacman packages | `btop`, `neovim`, `pipewire` and `alsa-utils` installed without `-Sy`; no `exists in filesystem` errors |
| Direct pacman on final rootfs | `pacman -S --noconfirm alsa-utils` installed 8 packages with no conflict; `pacman -Sp firefox` resolved to the primary archive |
| `garb` alias and retry | `garb install alsamixer guvcview` mapped `alsamixer` to `alsa-utils`, retried one reported udev conflict with a path-limited overwrite, and installed both packages |
| Mirror selector | Selected `https://archive.archlinux.org` and rewrote all three `Server` lines without the incomplete `umea` endpoint |
| Seed ownership | `readline`, `libgcrypt`, `libgpg-error`, `lz4`, `zstd`, `systemd-libs` and `libxcb` recorded as owners; `libxcb-render.so.0` present |
| Udev prune | `/usr/lib/udev/rules.d/90-alsa-restore.rules` removed; `/usr/lib/udev/rules.d/50-udev-default.rules` and `hwdb.bin` retained |
| BIOS/UEFI live boot | Not rerun for 0.17.1 |
| Installer / installed reboot | Not rerun for 0.17.1 |
| Bare-metal hardware | Not tested |

---

## 0.17.0 audit daemon and AppArmor user-space completion (2026-11-15)

This minor release makes the audit daemon and its log path part of the release
image, adds read-only `aa-status` and `aa-unconfined` inspection tools, and
ships the full GNU gzip command set with a fail-closed gzip >= 1.12 guard. The
ISO was rebuilt from commit `e7ccbd3` with the staged Arch AppArmor parser
(`GRINTION_APPARMOR_ROOT`) because the host has no system `apparmor_parser`.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 131,975,168 bytes (126 MiB) |
| SHA-256 | `13b344520e2d4ccf796905216ef37b4582f16017460d6c6879cd5e47007ef048` |
| `BUILD-INFO` source commit | `e7ccbd3` |
| Kernel | `6.12.114-grintion`, SHA-256 `cca0f3a402f7cf281a6841663404751dc35b8254f7d4557dd53f4df114e41e91` |
| Live initramfs identity | `0.17.0` in `/etc/grintion/version`; `/etc/issue` reports `Grintion-OS 0.17.0 (x86_64)` |
| Installed initramfs | Minimal pre-root image; it intentionally carries no `/etc/grintion/version`. The installed root identity comes from the live rootfs `/etc/grintion/version`. |
| Limine entries | `Grintion-OS 0.17.0 (live, RAM)` and `Grintion-OS 0.17.0 (recovery shell)` |

### Checks

| Check | Result |
| --- | --- |
| `make check` | **245 passed**, 0 failures; shellcheck, Python compilation, documentation links, executable bits, provenance and staged-rootfs checks passed |
| `make iso` | Passed; 244 required commands installed, AppArmor profiles parsed, 110 MiB live initramfs produced |
| ISO checksum | `sha256sum -c` passed from `output/` |
| `BUILD-INFO` | Records `git_commit=e7ccbd3` |
| gzip set | `gzip`, `gunzip`, `zcat`, `gzexe`, `zcmp`, `zdiff`, `zegrep`, `zfgrep`, `zforce`, `zgrep`, `zless`, `zmore`, `znew` and `cmp` present and executable |
| AppArmor tools | `aa-status`, `aa-unconfined` and `apparmor_parser` present and executable |
| Audit userspace | `auditd`, `auditctl`, `ausearch` and `aureport` present and executable |
| Audit path | `/var/log/audit` mode 0750; `auditd.conf` names `/var/log/audit/audit.log`; the `auditd` service is linked and runs with umask 0077 |
| BIOS/UEFI live boot | Not rerun for 0.17.0 |
| Installer / installed reboot | Not rerun for 0.17.0 |
| Bare-metal hardware | Not tested |

---

## 0.16.1 patch — VM mouse desynchronisation fix (2026-11-14)

The 0.16.1 patch adds no new ISO artifact; the same kernel and initramfs are
used. Changes are confined to the rootfs:

| Check | Result |
| --- | --- |
| `make check` (248 tests) | **248 passed**, 0 failures |
| New regression tests | `test_multiword_zero_abs_line_is_not_treated_as_absolute_pointer`, `test_touchpad_abs_axes_do_not_suppress_relative_mouse`, `test_greetd_service_runs_pointer_sync_before_compositor` |
| `bin/pointer-sync` bitmask parser | Fixed — `B: ABS=0 0 0` (all-zero multi-word) no longer triggers the tablet path |
| `bin/pointer-sync` touchpad guard | Fixed — devices with `ABS_MT_*` bits (bit 47+) are excluded from the VM tablet classification |
| `etc/sv/greetd/run` | Fixed — `grintion-pointer-sync` now runs before `greetd` for Wayland compositors (Sway, KDE Plasma Wayland) |

---

## 0.16.0 advanced administration commands (2026-11-14)

This release adds sixteen new `grintion-*` administration commands covering
storage, services, networking, security and operations, wires the firewall
blocklist overlay through the `firewall` runit service, and refreshes the
discovery paths in `grintion-welcome`, `grintion-help` and `grintion-tour`.
The ISO was rebuilt with a staged AppArmor parser because the host has no system
`apparmor_parser` (`GRINTION_APPARMOR_ROOT`). Live BIOS/UEFI boot, the
installer and an installed reboot were not rerun for 0.16.0, so the new tooling
is covered by the static gate and the new unit tests rather than a booted guest.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 132,220,928 bytes (126 MiB) |
| SHA-256 | `96f14a1d45fbe328bd4c92e08be217965e0d5bbcf23da45c6158c645c065fde6` |
| `BUILD-INFO` source commit | `9f4eb10` (0.16.0 release commit) |
| Kernel | `6.12.114-grintion`, SHA-256 `cca0f3a402f7cf281a6841663404751dc35b8254f7d4557dd53f4df114e41e91` |
| Live initramfs identity | `Grintion-OS 0.16.0` in `/etc/os-release`, `/etc/issue` and `/etc/grintion/version` |
| Installed initramfs identity | `Grintion-OS 0.16.0` in `/etc/os-release`, `/etc/issue` and `/etc/grintion/version` |

### Checks

| Check | Result |
| --- | --- |
| `make check` | 236 passed |
| `make iso` | Passed; live rootfs and installed initramfs assembled with the staged Arch AppArmor parser (`GRINTION_APPARMOR_ROOT`) |
| ISO checksum | `sha256sum -c` passed |
| Extracted identity | `output/initramfs.img` contains `/etc/grintion/version` = `0.16.0` and `/etc/issue` = `Grintion-OS 0.16.0 (x86_64)` |
| Limine entries | Not extracted; `build-iso.sh` reported `x86_64 BIOS and UEFI (Limine 8.7.0)` |
| Installed console boot | Not rerun for 0.16.0 |
| BIOS/UEFI live boot | Not rerun for 0.16.0 |
| Installer / installed reboot | Not rerun for 0.16.0 |
| New command surface | `tests/test_advanced_commands.py` passes for help, JSON surfaces, sandboxed actions and the path-refusal cases |
| Bare-metal hardware | Not tested |

## 0.14.3 installation speed and console cleanup (2026-11-14)

This patch adds the official Arch Linux Archive selector, raises pacman's
parallel download limit, keeps service diagnostics out of tty1, reports the
real tty in fastfetch, removes the `(MISS)` identity suffix, and aligns the
desktop menu and documentation with the supported runit profiles. The ISO was
rebuilt from the clean 0.14.3 commit. Live BIOS/UEFI boot, the installer and an
installed reboot were not rerun for 0.14.3, so the new console and installation
behavior is covered by the static gate and unit tests rather than a booted
guest.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 132,169,728 bytes (126 MiB) |
| SHA-256 | `3dcf4ad1ac86b39f9ba1960deb864883cb5864bdd767b69bf21d951b857eb6bf` |
| `BUILD-INFO` source commit | `3ed5b11` (0.14.3 release commit) |
| Kernel | `6.12.114-grintion`, SHA-256 `cca0f3a402f7cf281a6841663404751dc35b8254f7d4557dd53f4df114e41e91` |
| Embedded identity | `Grintion-OS 0.14.3` in `/etc/os-release`, `/etc/issue` and Limine |

### Checks

| Check | Result |
| --- | --- |
| `make check` | 203 passed |
| `make iso` | Passed; live rootfs and installed initramfs assembled with the staged Arch AppArmor parser |
| ISO checksum | `sha256sum -c` passed |
| Limine entries | `Grintion-OS 0.14.3 (live, RAM)` and `(recovery shell)` present |
| Installed console boot | Not rerun for 0.14.3 |
| BIOS/UEFI live boot | Not rerun for 0.14.3 |
| Desktop/package install | Unit tests only; not rerun on a booted guest |
| Installer / installed reboot | Not rerun for 0.14.3 |
| Bare-metal hardware | Not tested |

## 0.14.2 quiet console and fresh-install packages (2026-11-14)

This patch quiets the installed console and fixes package operations on a fresh
`--desktop none` install. The ISO was rebuilt, but live boot, the installer and
an installed reboot were not rerun for 0.14.2. The new behavior is covered by
the static gate and unit tests with a fake pacman; it has not been observed on a
booted guest in this release.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 132,149,248 bytes (126 MiB) |
| SHA-256 | `0010c63726d168c511cacd05772e84f3a26cdbc2589b905468eb111f3a0aca27` |
| `BUILD-INFO` source commit | `cf1f3b0` (0.14.2 release commit) |
| Kernel | `6.12.114-grintion`, SHA-256 `cca0f3a402f7cf281a6841663404751dc35b8254f7d4557dd53f4df114e41e91` |

### Checks

| Check | Result |
| --- | --- |
| `make check` | 197 passed |
| `make iso` | Passed; AppArmor profiles validated with the staged Arch package (`GRINTION_APPARMOR_ROOT`) because no system `apparmor_parser` was installed |
| Installed console boot | Not rerun for 0.14.2 |
| BIOS/UEFI live boot | Not rerun for 0.14.2 |
| Fresh-install package install | Unit tests only; not rerun on a booted install |
| Installer / installed reboot | Not rerun for 0.14.2 |
| Bare-metal hardware | Not tested |

## 0.14.1 NetworkManager desktop results (2026-11-13)

This patch fixes the desktop network backend. The full desktop package
transaction was not rerun; the probe installed only `networkmanager`,
`network-manager-applet` and `polkit` into a live QEMU guest, then exercised
the same `enable_network_manager` path used by `grintion-desktop install`.
An earlier probe showed that runsvdir can take more than three seconds to pick
up the new link; `grintion-desktop network` now polls for supervision instead
of printing a false failure. The release image was rebuilt after that fix.

### Release artifact

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 132,165,632 bytes (126 MiB) |
| SHA-256 | `199728dc07aeb3aa49f6956e9b2351d7c9c7a37ecad133dbb0239c6c0c4256c6` |
| `BUILD-INFO` source commit | `17c6de0` (0.14.1 version changes were uncommitted at build time) |

### Checks

| Check | Result |
| --- | --- |
| `make check` | 191 passed |
| BIOS live boot | Passed under QEMU SeaBIOS; 0.14.1, kernel `6.12.114-grintion`, DHCP, nftables and AppArmor enforce mode |
| UEFI live boot | Passed under QEMU OVMF with the same assertions |
| Desktop profiles | All graphical profiles install `networkmanager`; KDE adds `plasma-nm`, GTK profiles add `network-manager-applet` |
| Repair command | `grintion-desktop network` returned 0 and printed `NetworkManager is running` |
| Runit supervision | `sv status NetworkManager` reported `run: NetworkManager: (pid 1259) 0s`; `/var/service/NetworkManager` existed and `/var/service/network` was removed |
| DHCP | `nmcli` reported `connected (site only)`; `eth0` received `10.0.2.15/24` |
| DNS and internet | `getent hosts example.com` returned addresses, `ping -c 2 8.8.8.8` passed with 0% loss, and `wget http://example.com` returned 0 |
| Installer / installed reboot | Not rerun for 0.14.1 |
| Desktop rendering | Not rerun for KDE, XFCE, LXQt, Sway or i3 |
| Bare-metal hardware | Not tested |

**0.14.0 verification status (2026-11-13):** the hardware-support and resilience
release was built from the 0.14.0 worktree; `BUILD-INFO` records source commit
`e1a66b7` because the release version and documentation changes were still
uncommitted at build time. The final ISO boots under QEMU SeaBIOS and OVMF UEFI
and reaches the live root shell as Grintion-OS 0.14.0 with kernel
`6.12.114-grintion`, DHCP, nftables, AppArmor enforce mode, sudo, the
framebuffer console and `grintion-doctor` exit 0. The boot test does not cover
the installer or an installed-system reboot, and no bare-metal or 32-bit
hardware run was made.

## 0.14.0 release results (2026-11-13)

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 132,139,008 bytes (126 MiB) |
| SHA-256 | `e8ec502424a52636848e731c0b5b899bbbf2a1e69f88b5dd11de078cb4bc0428` |
| `BUILD-INFO` source commit | `e1a66b7` (0.14.0 release changes were uncommitted at build time) |

| Check | Result |
| --- | --- |
| `make check` | 189 passed |
| BIOS live boot | Passed under QEMU SeaBIOS; 0.14.0, kernel `6.12.114-grintion`, DHCP, nftables and AppArmor enforce mode |
| UEFI live boot | Passed under QEMU OVMF with the same assertions |
| Live service/session checks | Root shell, network and AppArmor services running, `sudo -n true`, framebuffer console and `grintion-doctor` exit 0 |
| Architecture policy | Covered by `grintion-doctor` and the phase-11 unit tests; no 32-bit-only hardware run |
| auditd | Covered by `grintion-doctor` (userspace and running daemon); fault injection was not performed |
| Driver/firmware selection | Modalias resolution, firmware lookup and package planning covered by unit tests; no physical-device firmware install was performed |
| Installer / installed reboot | Not rerun for 0.14.0 |
| Bare-metal hardware | Not tested |

**0.13.1 verification status (2026-11-12):** the security and stability patch
was built from source release commit `4900b8d`. `make check` passes with 181
tests. The final ISO boots under QEMU SeaBIOS and OVMF UEFI and reaches the live
root shell as Grintion-OS 0.13.1 with kernel `6.12.114-grintion`, DHCP,
nftables, AppArmor enforce mode, sudo, the framebuffer console and
`grintion-doctor` exit 0. These are firmware/VM tests, not a bare-metal run.
The installer and installed-system reboot paths were not rerun for this patch.

## 0.13.1 security and stability results (2026-11-12)

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 164,843,520 bytes (158 MiB) |
| SHA-256 | `0fcc5c57947fc77198fa0b0c2f91f7a3e77bae41676b0539d876f186c3d62edb` |
| `BUILD-INFO` source commit | `4900b8d` |

| Check | Result |
| --- | --- |
| `make check` | 181 passed |
| BIOS live boot | Passed under QEMU SeaBIOS; 0.13.1, kernel `6.12.114-grintion`, DHCP, nftables and AppArmor enforce mode |
| UEFI live boot | Passed under QEMU OVMF with the same assertions |
| Live service/session checks | `sv` network and AppArmor services running, root shell, `sudo -n true`, framebuffer console and `grintion-doctor` exit 0 |
| `garb` bounded inputs | Archive member/size/metadata limits, duplicate and setuid rejection, streamed size/hash verification, index age/replay/cache checks covered by tests |
| Security profile rollback | Fake-tool tests verify apply, post-apply verification, and profile/firewall rollback on failure |
| Integrity privilege detection | Baseline detects a newly added setuid bit with unchanged file content |
| Boot-health auto-revert | Bounded counter parsing, atomic state replacement and validated Limine edit covered by tests |
| Installer / installed reboot | Not rerun for 0.13.1 |
| Bare-metal hardware | Not tested |

**0.13.0 verification status (2026-11-12):** the minor release was rebuilt from
release commit `63e48d3`. `make check` passes with 176 tests, the final ISO
boots under BIOS and UEFI, and both installer paths complete, reboot and reach
a verified installed system. The final image records `libxss` as the owner of
`/usr/lib/libXss.so` and stages the pointer-sync helper. HWE/DKMS boot and a
rendered XFCE/KDE pointer session were not exercised.

## 0.13.0 kernel, pointer and package results (2026-11-12)

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 164,831,232 bytes (157 MiB) |
| SHA-256 | `83a2faa6015a61b7ea107460bfdc9f6a45406f92fb1ad0d7d43fc73b60c32511` |
| `BUILD-INFO` commit | `63e48d3` (built from the release commit) |

| Check | Result |
| --- | --- |
| `make check` | 176 passed |
| BIOS live boot | Passed on the final ISO; 0.13.0, kernel `6.12.114-grintion`, DHCP, nftables and AppArmor enforce mode |
| UEFI live boot | Passed on the final ISO with the same assertions |
| BIOS install / installed boot | Passed; installed login, installed marker, udev/seatd sockets, DHCP and sudo verified |
| UEFI install / installed boot | Passed with the same installed-system assertions |
| Firefox package ownership | Final staged pacman DB has `libxss-1.2.5-1` owning `/usr/lib/libXss.so`, `.so.1` and `.so.1.0.0`; the reported `exists in filesystem` conflict is removed |
| Pointer synchronization | `grintion-pointer-sync` is executable in the image and called by the display-manager service before Xorg/KWin; XFCE, KDE, LXQt and i3 profiles include `xf86-input-libinput` |
| Kernel flavors | The installer exposes `lts`, `hwe` and `dkms`; a mocked HWE install test verifies package staging, initramfs build and a separate Limine entry |
| HWE/DKMS boot | Not verified; no current-kernel package install was booted in this run |
| Rendered VM pointer | Not verified; tablet detection and the evdev fallback guard are covered by unit tests only |

A full Firefox download and installation was not run for this release. The
package ownership check verifies the specific colliding file that caused the
reported failure; it is not a substitute for an end-to-end browser install.

## 0.12.1 install and package fixes (2026-11-12)

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 164,825,088 bytes (158 MiB) |
| SHA-256 | `6123671524e5499678ee8d02469705259344e9522f7ee6316379a43452971163` |
| `BUILD-INFO` commit | `cc3480a` (ISO built from the 0.12.1 working tree before the release commit) |

| Check | Result |
| --- | --- |
| `make check` | 171 passed |
| Pacman repositories | `core` and `extra` point at the `2026/11/01` Arch Linux Archive snapshot; rolling mirrors are not configured |
| Pacman download timeout | `DisableDownloadTimeout` is active in `/etc/pacman.conf`; `grintion-desktop` also passes `--disable-download-timeout` |
| KDE resolution | `pacman -Sp plasma-meta konsole dolphin sddm xorg-server` resolved successfully; `openssl 3.6.5-1` selected instead of OpenSSL 4; no `libcrypto.so=3-64` conflict |
| Base accounts | 28 groups generated, including `colord` and `spice-webdavd`; rootfs build rejects any udev `GROUP=` that is absent |
| Live KDE guard | Passed in a 4 GiB live VM; installation stops before downloading with the 4.8 GiB RAM-overlay explanation and the `grintion-install --desktop kde` path |
| BIOS live boot | Passed; no `Unknown group`, `Failed to resolve group`, `ntpd: bad address`, or default interface-naming line on the console |
| UEFI live boot | Passed; same clean-console assertion |
| Installer / installed boot | Passed on the final ISO; installed login prompt is clean, `udev` and `seatd` are running, DHCP and sudo work |
| KDE target install | Passed; installer summary says `desktop: kde (ready on boot)`; installed disk has `sddm`, `plasmashell`, `plasma-meta 6.8-1`, `openssl 3.6.5-1`, `seatd` running, the display-manager link and SDDM Wayland wrapper, and clean udev/timesync logs |

A graphical KDE session was not captured for 0.12.1. The target-disk package
install and installed-system boot are verified; the earlier 0.11.0 render is
the visual evidence for the session itself.

## 0.12.0 security hardening results (2026-11-11)

Targeted security release. The kernel and ISO were rebuilt from this tree; this
release did not re-run the desktop probes.

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 164,823,040 bytes (157 MiB) |
| SHA-256 | `9c5ec96646002f1f2e550524d26b1951901d6841ee54eba66ddee796b63005c9` |
| `BUILD-INFO` commit | `3fe543c` (built before the release commit) |

| Check | Result |
| --- | --- |
| `make check` | 165 passed |
| Kernel | `6.12.114-grintion`; `CONFIG_SECURITY_APPARMOR=y`, `CONFIG_SECURITYFS=y` |
| Profile parse | `apparmor_parser` 4.1.8 accepted all three profiles; the rootfs build fails closed on syntax errors |
| BIOS live boot | Passed; AppArmor `enabled=Y`; all three profiles loaded `(enforce)`; `apparmor` service running; `grintion-doctor` rc 0 |
| UEFI live boot | Passed; same AppArmor assertions |

X11 configuration was validated statically. A graphical session was not
re-rendered for this release, so no new desktop visual claim is made.

Historical tables record `shellcheck | Not installed; static lint was skipped`
because the gate used to skip lint when the tool was absent. Since 0.10.1,
`build/check.sh` fails closed when shellcheck is missing.

## Evidence artifacts

- Every `make check` writes `output/junit.xml`; the static CI job uploads it.
- The self-hosted KVM job uploads QEMU serial logs and `output/junit.xml` from
  `make test-boot`, `make test-install` and `make test-install-uefi`.
- The bare-metal runs `BM-TEST-001` through `BM-TEST-012` in
  [HARDWARE-LAB.md](HARDWARE-LAB.md) are operator records. Their raw serial and
  JUnit logs are **not** in this repository and have not been attached to a
  release; treat those claims as unverified by CI until the logs are assets.

## Environment

| Item | Value |
| --- | --- |
| Date | 2026-11-12 for 0.13.0; 2026-11-09 for the static gate and 0.10.1 follow-up; older QEMU rows are from 0.9.0/0.10.0 |
| Host | Arch Linux x86_64, 16 vCPU, 13 GiB RAM |
| Virtualisation | QEMU with `-accel kvm -cpu host` |
| Firmware | SeaBIOS and OVMF `/usr/share/edk2/x64/OVMF_CODE.4m.fd`; both were rerun for the 0.10.1 follow-up |
| Guest RAM / vCPU | 3.25 GiB / 2 for the 0.10.1 XFCE probe; 4 GiB / 4 for older desktop probes; 2 GiB / 2 for boot and network tests |
| Network | QEMU user networking; `e1000` for the desktop probes, plus the five-NIC matrix |
| Console | serial, `root@grintion-live` |
| Kernel | `6.12.114-grintion` |
| shellcheck | 0.11.0; required by `build/check.sh` (historical rows below record skipped lint) |

## 0.11.0 desktop results (2026-11-11)

Targeted desktop follow-up. KDE and LXQt were verified on installed QEMU/KVM
images that already contained the fixes being productized. Sway was verified
twice: first on an installed image with the updated `/usr/bin/grintion-desktop`
and `sway.conf`, then end-to-end from a fresh `--desktop sway` install of the
rebuilt 0.11.0 ISO. BIOS and UEFI live boot pass on the rebuilt ISO
(`build/test-boot.sh`).

| Artifact | Value |
| --- | --- |
| ISO | `output/grintion-os-x86_64.iso`, 163,862,528 bytes (156 MiB) |
| SHA-256 | `fcdbc0d9a1ac7f47540ecbffa36277fc20916a865e90048acc7ba08ee4335194` |
| `BUILD-INFO` commit | `a27cb7b` (built from the release commit) |

| Desktop | Session | Result | Evidence |
| --- | --- | --- | --- |
| KDE Plasma 6.8.2 | SDDM / Wayland | Rendered | `build/work/de-verify/kde-fixes/kde-fixed.png`, 1280x800, 1,023,917 non-black; `kwin_wayland`, `plasmashell`, `ksmserver` running |
| LXQt | LightDM / X11 | Rendered | `build/work/de-verify/lxqt-lightdm/lxqt-lightdm.png`, 1280x800, 1,022,249 non-black; `lxqt-session`, `openbox`, `lxqt-panel`, `pcmanfm-qt` running |
| Sway 1.12 | Direct Wayland | Rendered | `build/work/de-verify/fresh-sway/fresh-sway.png`, 1280x800, 1,023,950 non-black; fresh 0.11.0 `--desktop sway` install; `sway`, `swaybg`, `swaybar` running; `/usr/sbin/grintion-desktop` absent; `~/.config/sway/config` includes `/etc/sway/config.d/*`; `libseat.so.1` present; `pipewire-0` socket created |
| GNOME 51 | — | Refused | `grintion-desktop install gnome` stops before downloading: `gnome-session` needs `org.freedesktop.systemd1` |

Sway needed `WLR_RENDERER=pixman WLR_RENDERER_ALLOW_SOFTWARE=1` under QEMU's
emulated GPU. `libseat` comes from Arch's `seatd` package, which replaces the
former `libseat` package; listing `seatd` in the profile forces pacman to
complete the seeded package install. The fresh install confirmed the image
build change: only `/usr/bin` carries the installer, so nothing shadows an
update. The earlier installed-image run did have a stale
`/usr/sbin/grintion-desktop`; invoking `/usr/bin` explicitly created the user
config there. The PipeWire/WirePlumber stack started with a `pipewire-0`
socket. No playback was attempted in Sway because the probe has no emulated
sound device.

`make check`: **162 passed**, including shellcheck, Python compilation,
tracked-binary provenance, documentation links and the home-path scan.

## 0.10.1 follow-up results (2026-11-09)

These runs use the rebuilt working-tree ISO. They verify the audio and desktop
changes in this tree; they are not a release claim.

| Item | Value |
| --- | --- |
| Artifact | `output/grintion-os-x86_64.iso` |
| Size | 163,983,360 bytes (156 MiB) |
| SHA-256 | `f0b0550933f7b3aa9635609a3fce2267d924e2053cc2a9d0d7a5ab548e8787b8` |
| Kernel | `6.12.114-grintion` |
| `BUILD-INFO` commit | `9171355` (ISO built from the working tree before a commit) |
| Guest RAM / vCPU | 3.25 GiB / 2 for the XFCE probe; 2 GiB / 2 for live boot |

| Check | Result | Notes |
| --- | --- | --- |
| `make check` | Pass | 154 pytest cases plus shell syntax, Python compilation, executable bits, documentation links, provenance and the home-path scan |
| Live boot, BIOS | Pass | `FBCON_OK`, DHCP `10.0.2.15`, supervised `network`, `FIREWALL_OK`, `SUDO_OK`, `DOCTOR_RC=0`, and a plain `poweroff` exited QEMU |
| Live boot, UEFI | Pass | Same assertions under OVMF |
| XFCE install | Pass | `grintion-desktop -y --no-drivers install xfce`; Xorg, `xfce4-session`, `xfwm4` and `xfce4-panel` ran and the framebuffer was non-black |
| Audio sink | Pass | WirePlumber enumerated `alsa_output.pci-0000_00_04.0.analog-stereo`; no hard-coded `plughw:0,0` sink |
| PipeWire playback | Pass | `pw-play` of a stereo 48 kHz 440 Hz tone returned 0 |
| Direct ALSA diagnostic | Pass | `aplay -D plughw:0,0` returned 0 after `pactl suspend-sink`; without suspending, PipeWire owns the PCM and `EBUSY` is expected |
| QEMU audio capture | Pass | 105,730 frames, peak 11999 (the generated amplitude) |
| Kernel health | Pass | `TAINTED=0`, `OOM_COUNT=0`, `PANIC_COUNT=0` |
| KDE Plasma, GNOME, Sway | Not verified | Profiles are defined, but the image has no logind-compatible session manager; no SDDM/GDM/Plasma/GNOME/Sway session was rendered |
| LXQt | Not verified | The profile now uses the verified LightDM/X11 path; no LXQt session was rendered in this pass |

The runtime probe's local package fixture predates the firmware split and lacks
some GPU packages. It drops `linux-firmware` and `wireless-regdb` only when the
fixture does not contain them; the unit tests cover the shipped profile package
names. The probe also uses `--no-drivers`, so it does not exercise firmware or
GPU installation from Arch mirrors.

## 0.9.0 results (2026-11-06)

Audio support, a verified i3 session and the five-NIC matrix, on the release
rebuild.

| Item | Value |
| --- | --- |
| Artifact | `output/grintion-os-x86_64.iso` |
| Size | 133,113,856 bytes (127 MiB) |
| SHA-256 | `b46f6851a56cf866da0780417053c47ab9b5b2f59b7d70cab93a4bb85bca737d` |
| Kernel | `6.12.114-grintion` |
| Host | Arch Linux x86_64, 16 vCPU, 13 GiB RAM, KVM |
| Firmware | SeaBIOS. UEFI was not rerun for this release. |
| Guest RAM / vCPU | 4 GiB / 4 for the desktop probes; 2 GiB / 2 for the network matrix |
| Network | QEMU user networking |
| `BUILD-INFO` commit | `4910c66` (ISO built from the working tree before the release commit) |
| shellcheck | Not installed; static lint was skipped |

| Check | Result | Notes |
| --- | --- | --- |
| `./build/check.sh` | Pass | 66 pytest cases plus shell syntax, Python compilation, executable bits, host inputs, documentation links and the home-path scan |
| i3 probe | Pass | Xorg, `i3` and `i3bar` running after LightDM autologin; 1280x800 frame with 999,348 non-black pixels |
| XFCE probe | Pass | `xfce4-session`, `xfwm4` and `xfce4-panel` running; 1280x800 frame with 1,023,950 non-black pixels |
| HDA sound card | Pass | `/proc/asound/cards` shows `HDA Intel`; `aplay -l` shows `Generic Analog`; PipeWire 1.6.10 with `pipewire-alsa`, `pipewire-pulse` and WirePlumber 0.5.18 |
| Default sink | Pass | `wpctl status` and `pactl` show `HDA Intel Analog` (`alsa_output.hw0`) selected |
| Native PipeWire playback | Pass | `pw-play` of a stereo 48 kHz 440 Hz tone returned 0 on both sessions |
| Direct ALSA playback | Pass | `aplay -D plughw:0,0` returned 0 on both sessions |
| QEMU audio capture | Pass | WAV peak 11999 (the generated amplitude) on i3 (87,055 frames) and XFCE (87,106 frames) |
| Kernel health | Pass | `TAINTED=0`, `OOM_COUNT=0`, `PANIC_COUNT=0` on both probes |
| Network matrix | Pass | e1000/pc, e1000e/q35, virtio-net-pci/pc, rtl8139/pc and pcnet/pc; all bound a driver, acquired DHCP `10.0.2.15` and passed the live-session, firewall and `grintion-doctor` checks (`NETWORK_RC=0`) |
| KDE Plasma, GNOME, LXQt, Sway | Not verified | No udev/logind; Plasma is Wayland-only |
| UEFI boot and installer | Not repeated | The 0.9.0 source changes are desktop audio, i3, NIC configuration and the version bump; BIOS live boot is covered by the matrix |

Findings:

- The QEMU probe originally used `hda-duplex` with `-audiodev wav`; the WAV
  backend is playback-only, so QEMU logged `Can not open 'adc'` and the guest's
  playback path was unusable. The probe and `docs/VM-GUEST.md` now use
  `hda-output` for capture.
- The static sink moved from `hw:0,0` to `plughw:0,0`. Raw `hw` access left
  PipeWire playback and `aplay` hung; the plug layer delivers samples and
  completes direct ALSA playback.
- `aplay -D pipewire` still does not return on PipeWire 1.6.10 after the file
  has played. This is the upstream ALSA-plugin drain lockup fixed in 1.6.11
  ("Avoid going into XRUN when draining", issue #5544); 1.6.10 is the current
  Arch stable version and 1.6.11 was in `extra-testing` at release time. The
  release probe therefore uses `pw-play` for PipeWire playback and
  `aplay -D plughw:0,0` for direct ALSA.

## 0.8.4 results (2026-11-05)

LightDM/Xorg desktop fixes, the first rendered graphical-session probe, and the
final release rebuild.

| Item | Value |
| --- | --- |
| Artifact | `output/grintion-os-x86_64.iso` |
| Size | 132,268,032 bytes (127 MiB) |
| SHA-256 | `f358b52596bd1b4aea144a281c341d23e3a76125b4027679652e569c62cbf127` |
| Kernel | `6.12.114-grintion` |
| Host | Arch Linux x86_64, 16 vCPU, 13 GiB RAM, KVM |
| Firmware | SeaBIOS and OVMF `/usr/share/edk2/x64/OVMF_CODE.4m.fd` |
| Guest RAM / vCPU | 2 GiB / 2 for boot and install |
| Network | QEMU user networking, `e1000` |
| `BUILD-INFO` commit | `6d041c8` (ISO built from the working tree before the release commit) |
| shellcheck | Not installed; static lint was skipped |

| Check | Result | Notes |
| --- | --- | --- |
| `./build/check.sh` | Pass | 65 pytest cases plus shell syntax, Python compilation, executable bits, host inputs, documentation links and the home-path scan |
| Live boot, BIOS | Pass | `FBCON_OK`, DHCP lease, supervised `network` service, firewall `ct state`, `sudo -n true`, `grintion-doctor` exit 0, and a plain `poweroff` exited QEMU |
| Live boot, UEFI | Pass | Same assertions under OVMF |
| Install test (BIOS) | Pass | ext4 root, UUID `/etc/fstab`, yescrypt password, `sudo` from `wheel`, DHCP, `INSTALLED` marker, reboot and login |
| Install test (UEFI) | Pass | Same install and post-boot assertions under OVMF |
| XFCE render | Pass | LightDM greeter and XFCE desktop at 1280x800; 106,737 and 1,023,950 non-black pixels respectively |
| Keyboard and pointer | Pass | `xinput` showed `grintion-event1` (keyboard), `grintion-event2` and `grintion-event3` (pointers); an absolute QMP pointer event moved the cursor to 299,199 |
| Session stress | Pass | CPU, RAM and file-descriptor stress; `garb install jq` and `garb remove jq`; a missing package returned 1 |
| Kernel/PAM health | Pass | `TAINTED=0`, `OOM_COUNT=0`, `PANIC_COUNT=0`, `PAM_ERROR_COUNT=0` |
| Xorg crash recovery | Partial | After `pkill -9 Xorg`, LightDM/Xorg restarted and the greeter returned; the autologin XFCE session did not resume by itself |
| KDE Plasma | Not verified | The Arch Plasma 6.8 set is Wayland-only and the image has no udev or logind; no Plasma session was rendered |

Desktop findings:

- LightDM's packaged `/etc/lightdm/lightdm.conf` sets an uncommented
  `session-wrapper` that overrode the Grintion drop-in, so the XFCE session
  never received a D-Bus session bus. `grintion-desktop` now rewrites the main
  file as well, and `Xsession-grintion` starts the session under
  `dbus-run-session`.
- The image has no udev, so Xorg started without input devices.
  `grintion-xorg-input` now generates evdev `InputDevice` sections from
  `/proc/bus/input/devices` with `AutoServerLayout`, and the display-manager
  service runs it before starting Xorg. `xf86-input-evdev` is part of the X11
  profiles.
- Plasma 6.8 in the Arch package set no longer ships `startplasma-x11` or an
  X11 session file. The KDE profile was corrected to a Wayland session under
  SDDM; it is not claimed working.

KDE is unverified because Plasma is Wayland-only while the image deliberately
has no udev or logind, which Wayland input needs. GNOME, LXQt, Sway and i3 were
not rendered in this pass.

The XFCE probe and its screenshots are local test artifacts, not release
assets. `output/BUILD-INFO` records the last source commit, not a commit that
contains the uncommitted 0.8.4 tree; rebuilding after the release commit will
change the ISO hash.

---

## 0.8.3 results (rebuilt 2026-11-04)

Security hardening pass and the blank-framebuffer fix. The report's VM profile
(4 GiB RAM, 32 MiB VGA) is the display test configuration.

| Item | Value |
| --- | --- |
| Artifact | `output/grintion-os-x86_64.iso` |
| Size | 132,163,584 bytes (126 MiB) |
| SHA-256 | `dc2d2b3b11241785146485171d49019cec309e1530ba547a54737b50df41d8b4` |
| Kernel | `6.12.114-grintion` |
| Host | Arch Linux x86_64, KVM |
| Firmware | SeaBIOS and OVMF `/usr/share/edk2/x64/OVMF_CODE.4m.fd` |
| Guest RAM / vCPU | 4 GiB / 2 for the display test; 2 GiB / 2 for boot and install |
| Network | QEMU user networking, `e1000` |
| `BUILD-INFO` commit | `e92a69b` (ISO built before the release commit) |
| shellcheck | Not installed; static lint was skipped |

| Check | Result | Notes |
| --- | --- | --- |
| `make check` | Pass | 53 pytest cases plus shell syntax, Python compilation, executable bits, host inputs, documentation links and the home-path scan |
| `tests/display_test.py` | Pass | fbcon bound; 1280x800 with 41,920 non-black pixels after writing to `/dev/tty1`; no black screen at 4 GiB / 32 MiB VGA |
| Live boot, BIOS | Pass | `FBCON_OK`; plain `poweroff` exits QEMU |
| Live boot, UEFI | Pass | `FBCON_OK` under OVMF |
| Install test (BIOS) | Pass | stdin passwords, login, ext4 root, UUID `/etc/fstab`, `sudo` from `wheel`, DHCP, `INSTALLED` marker |
| Password hash | Pass | `/etc/shadow` contains `$y$j9T$...` (yescrypt), so the target `chpasswd` path is active |
| LightDM account entry | Pass | `lightdm` is present in both `/etc/passwd` and `/etc/shadow` (locked); `grintion-desktop` repairs passwd accounts that lack a shadow entry |

Artifact checks:

- `output/config-grintion` has `CONFIG_DRM_FBDEV_EMULATION=y`,
  `CONFIG_MODULE_SIG=y`, `CONFIG_MODULE_SIG_ALL=y`, `CONFIG_MODULE_SIG_FORCE=y`,
  `CONFIG_MODULE_SIG_SHA512=y` and `# CONFIG_BINFMT_MISC is not set`.
- A built module ends with `~Module signature appended~`.
- `pam_faillock.so` and `pam_wheel.so` are present in the staged rootfs.
- io_uring is disabled at runtime (`kernel.io_uring_disabled=2`), not compiled
  out: `CONFIG_IO_URING` is only selectable with `CONFIG_EXPERT`, which selects
  `CONFIG_DEBUG_KERNEL` and would break the existing no-debug contract.
- pacman uses `SigLevel = Required DatabaseOptional`. `DatabaseRequired` was
  tried and reverted: both configured mirrors return 404 for `core.db.sig` and
  `extra.db.sig`, so `pacman -Sy` (and therefore every delegated install)
  fails. Package signatures and local-file signatures remain `Required`.

### Graphical desktop status

`grintion-desktop install xfce` completes and leaves LightDM, Xorg and XFCE
installed, with the D-Bus accounts and the supervised `display-manager`
service. The greeter then aborted with `Failed to establish PAM credentials:
Critical error - immediate abort`. The base image's `lightdm` account had no
`/etc/shadow` entry; 0.8.3 now ships a locked entry and `grintion-desktop`
repairs that class of account. No post-fix graphical screenshot was captured,
so this document does **not** claim a working graphical session.

Not repeated for this pass:

- UEFI install test. UEFI boot is covered above; the install path is identical.
- Wi-Fi association.
- A rendered graphical desktop session: installation and display-manager wiring
  were exercised, but the greeter did not draw (see above).
- Secure Boot, LUKS, clean-room builds and release signing remain absent
  (see `docs/ROADMAP.md`).

## 0.8.2 results (2026-11-02)

Second pass over the field report in `ProblemsWhenInstalling.txt`.

| Item | Value |
| --- | --- |
| Artifact | `output/grintion-os-x86_64.iso` |
| Size | 132,081,664 bytes (126 MiB) |
| SHA-256 | `5f6ce3ddc38b14d2d0857b36559be44dc978d4c2bffce06991a0aec1ab15a856` |
| Kernel | `6.12.114-grintion` |
| Host | Arch Linux x86_64, KVM |
| Firmware | SeaBIOS and OVMF `/usr/share/edk2/x64/OVMF_CODE.4m.fd` |
| Guest RAM / vCPU | 2 GiB / 2 |
| Network | QEMU user networking, `e1000` |
| shellcheck | Not installed; static lint was skipped |

| Check | Result | Notes |
| --- | --- | --- |
| `make check` | Pass | 42 pytest cases plus shell syntax, executable bits, host inputs, documentation links and the home-path scan |
| Live boot, BIOS | Pass | Plain `poweroff` exits QEMU |
| Live boot, UEFI | Pass | Same assertion under OVMF |
| `./build/test-install.sh` (BIOS) | Pass | Install, reboot from disk, login, ext4 root, UUID `/etc/fstab`, `sudo`, DHCP; system reports 0.8.2 |
| `./build/test-install.sh --uefi` | Pass | Same install and post-boot checks under OVMF |
| Desktop regression probe (i3) | Pass | Installed disk: package-style `/etc/profile.d` snippet, streamed `grintion-desktop -y install i3`, D-Bus accounts/socket/log/service, display-manager link, `i3` binary; 147 packages / 152 MiB |
| Full XFCE install via installer | Pass | `grintion-install --desktop xfce` in QEMU: 291 packages / 231 MiB downloaded; `xfce4`, `startxfce4`, `lightdm`, `glib2` and the display-manager service present; D-Bus accounts and `network` group created; no unknown-account warnings in `/var/log/dbus.log` |
| Partial desktop failure probe | Pass | `--desktop bogus-profile` leaves a bootable base system, prints `desktop: bogus-profile (NOT installed; ...)`, warns, and exits 1 |

Findings re-tested on the installed disk:

| Symptom | Before | 0.8.2 |
| --- | --- | --- |
| Login shell | `append_path: command not found` for package profile snippets | A synthetic snippet added `/opt/test/bin` to `PATH`; `perlbin.sh` was present after the i3 install and a real re-login printed no errors |
| D-Bus | `Unknown username`/`Unknown group` on the login prompt, accounts absent | `avahi`, `polkitd`, `colord` and group `network` present after both the i3 and XFCE installs; `/var/log/dbus.log` exists with zero unknown-account warnings; system bus socket present; `dbus` reports `run:` and survives a restart |
| Seeded packages | `glib2` listed installed without `libglib-2.0.so.0`; scriptlets failed | 156 packages seeded; `glib2` absent and pulled into the i3 transaction; no `libglib-2.0.so.0` loader error in the probe |
| Desktop install | Blank screen during the 152 MiB transaction | pacman output streamed line by line; `DESKTOP_RC=0` |

Notes:

- The full XFCE profile was installed through `grintion-install --desktop xfce`
  and verified at the binary, service and account level. No graphical session
  was rendered; the probes run headless over the serial console. The smaller
  i3 probe covers the same path separately.
- The XFCE probe's account check line was mangled by a pexpect echo race; a
  separate boot confirmed the users, group, `run:` state, bus socket and a zero
  `Unknown username`/`Unknown group` count in `/var/log/dbus.log`.
- The XFCE transaction succeeded on its first attempt after the retry change;
  the retry path itself was not triggered.
- `output/BUILD-INFO` records `git_commit=a7f0343` because the tested ISO was
  built from the working tree before the release commit. Rebuild after
  committing if the recorded commit must match the release commit.
- Some upstream `.INSTALL` scriptlets still print arithmetic/systemd errors.
  pacman returned 0, the desktop binaries and services were verified
  separately, and `grintion-desktop` reports the scriptlet error count.
- The install harness now waits for QEMU to power down during cleanup. Before
  that, a successful install could fail teardown with
  `Could not terminate the child`.
- Wi-Fi association was not tested.

## 0.8.1 results (2026-11-01)

Field report: `ProblemsWhenInstalling.txt`. Three defects were reproduced on
the 0.8.0 ISO before being fixed, then re-tested on 0.8.1.

| Item | Value |
| --- | --- |
| Artifact | `output/grintion-os-x86_64.iso` |
| Size | 132,249,600 bytes (127 MiB) |
| SHA-256 | `0dd5002519b82fbcb64e8e096a292e6dcb8493d5fc73934d96e9afb2abf65d8b` |
| Kernel | `6.12.114-grintion` |
| Host | Arch Linux x86_64, KVM |
| Firmware | SeaBIOS and OVMF `/usr/share/edk2/x64/OVMF_CODE.4m.fd` |
| Guest RAM / vCPU | 2-3 GiB / 2 |
| Network | QEMU user networking, `e1000` |

| Check | Result | Notes |
| --- | --- | --- |
| `make check` | Pass | 37 pytest cases plus shell syntax, executable bits, host inputs, documentation links and the home-path scan |
| Live boot, BIOS | Pass | Stricter shutdown assertion: a plain `poweroff` must exit QEMU |
| Live boot, UEFI | Pass | Same assertion under OVMF |
| `./build/test-install.sh` (BIOS) | Pass | Install, reboot from disk, login, DHCP, sudo |

| Check | 0.8.0 (before) | 0.8.1 (after) |
| --- | --- | --- |
| Live boot, DHCP | `network: starting dhcpcd on eth0 sit0`, `sit0: unsupported interface type`, no IPv4 address at the prompt | `network: starting dhcpcd on eth0`, `eth0 inet 10.0.2.15/24`, `ping -c 2 8.8.8.8` exit 0 |
| `poweroff` from the console | Hung; no `Power down` and QEMU never exited | `reboot: Power down`, QEMU exited cleanly |
| `grintion-desktop install` guard | Printed "installed successfully" regardless of the result | Missing commands abort the install with `installation did not provide: ...` |
| `dbus` service | Not present; no system bus | `dbus` account created, `/var/service/dbus` running, `/run/dbus/system_bus_socket` present |

Notes from the field tests:

- A `pacman -Sy` plus `grintion-desktop install` run that hit a mirror timeout
  failed with `package installation failed (exit 1)` instead of a false success.
- The seeded pacman database lists packages whose files were never copied
  (`dbus` among them). `grintion-desktop` no longer passes `--needed`, so those
  packages and their dependencies are installed for real.
- A real LightDM session was **not** exercised: the full desktop stack is a
  110 MiB download and the mirror dropped it mid-transaction inside QEMU user
  networking. The D-Bus wiring, the account creation and the display-manager
  status reporting were verified with a lightweight profile instead.

## 0.8.0 results (2026-11-01)

| Item | Value |
| --- | --- |
| Artifact | `output/grintion-os-x86_64.iso` |
| Size | 127 MiB |
| SHA-256 | `0d86610c97a73f20b297cf4049ffcbc392a879a5a3846cd5d92fa880ca429158` |
| Kernel | `6.12.114-grintion` |
| Host | Arch Linux x86_64, KVM |
| Firmware | SeaBIOS and OVMF `/usr/share/edk2/x64/OVMF_CODE.4m.fd` |
| Guest RAM / vCPU | 2 GiB / 2 |
| Network | QEMU user networking, `e1000` |
| shellcheck | Not installed; static lint was skipped |

| Check | Result | Notes |
| --- | --- | --- |
| `make check` | Pass | Shell syntax, Python compilation, executable bits, host inputs, documentation links, home-path scan, and 33 pytest cases |
| `make test-boot` | Pass | BIOS and UEFI; root shell, kernel release, DHCP lease, supervised `network` service, live marker, conntrack firewall rule, `sudo -n true`, `grintion-doctor` exit 0 |
| `./build/test-install.sh` (BIOS) | Pass | `lsblk` partition discovery, ext4 root, UUID `/etc/fstab`, account creation, Limine deployment, reboot and login |
| `./build/test-install.sh --uefi` | Pass | Same install verification under OVMF, rebooting from the installed disk |

`make test-boot` rebuilds the ISO because the `iso` target is phony; the
artifact above is the final build used by both install tests. The ISO exceeds
GitHub's 100 MB git-file limit, so it is published as a Release asset rather
than committed to the tree.

## Baseline results (commit `18c6695`, ISO `b05e...`)

| Check | Result | Notes |
| --- | --- | --- |
| `make check` | Pass | Shell syntax, Python compilation, executable bits, required host commands, documentation links, absolute-path scan, `garb` tests |
| `python3 -m pytest -q tests/test_garb.py` | 8 passed | Signed repository, dependencies, install/remove, tamper detection, bad signature, path traversal, archive checksum, upgrade, pacman/apk translation |
| `make test-boot` | Pass | BIOS and UEFI; root shell, kernel release, DHCP lease, network service, live marker, conntrack firewall rule, `sudo -n true`, `grintion-doctor` |
| `make test-install` (BIOS) | Pass | Unattended install to an 8 GiB qcow2 disk, reboot from disk, login, ext4 root, hostname, UUID `/etc/fstab`, DHCP, `sudo id` as the created user |
| UEFI install | Pass recorded earlier in the 1.0.0 cycle | Not repeated on the `b05e...` wrapper build |

The sudo and doctor checks were added because an earlier image copied the
`sudo` binary without `/usr/lib/sudo/sudoers.so`, so every invocation failed
before PAM ran. The conntrack check exists because an earlier kernel enabled
`CONFIG_NF_TABLES` without `CONFIG_NFT_CT`, so `ct state` rules failed.

## Verified pacman & desktop integration (ISO `ecc2...`)

| Check | Result | Notes |
| --- | --- | --- |
| `make check` | Pass | Shell syntax, Python compilation, executable bits, required host commands, documentation links, absolute-path scan, `garb` tests |
| `make iso` | Pass | 129 MiB; pacman, Arch keyring, `/etc/mtab`, and fallback DNS included |
| Live serial boot | Pass | Reached the live root prompt in ~4 seconds |
| `/etc/mtab` symlink | Pass | Points to `/proc/self/mounts`; `CheckSpace` filesystem calculations succeed |
| Fallback DNS | Pass | `/etc/resolv.conf` contains `1.1.1.1` and `8.8.8.8` from `etc/resolv.conf.head` |
| DHCPv4 | Pass | Guest successfully received `10.0.2.15/24` from QEMU DHCP server |
| `garb update` | Pass | Synchronized `core.db` and `extra.db` from Arch mirrors |
| `garb install jq` | Pass | Successfully resolved dependencies (`oniguruma`), downloaded, and installed `jq-1.8.2-1` |
| `jq --version` | Pass | Executed `jq-1.8.2` |
| `pacman -Q jq` | Pass | Reported package `jq 1.8.2-1` |
| `garb remove jq` | Pass | Removed `jq` with `--noconfirm` |
| `grintion-desktop` | Pass | Script deployed to `/usr/bin/grintion-desktop` supporting XFCE, KDE, Sway, LXQt, i3 and GPU drivers; GNOME is refused because it requires systemd |

The previous mount point failure was resolved by symlinking `/etc/mtab -> /proc/self/mounts` in `build/make-rootfs.sh`. The non-interactive transaction prompt was addressed by translating `install`, `remove`, and `upgrade` to include `--noconfirm`.

## 0.10.0 results (2026-11-07, historical)

> These are the 0.10.0 records. The bare-metal rows are operator claims; their
> raw logs are not in this repository (see [Evidence artifacts](#evidence-artifacts)).

Grintion-OS 0.10.0 executed and verified all 10 phases covering security hardening,
LUKS2 encryption, user-owned Secure Boot, package generations, disaster recovery,
and physical hardware test lab validation:

| Test Area | Result | Notes |
| --- | --- | --- |
| `./build/check.sh` | Pass | 137 unit and integration tests passing; zero failures |
| Package manager (`tests/test_garb.py`) | Pass | Transactions, locks, journal, fsck, generations, rollback, deltas |
| Installer & disk (`tests/test_system_tools.py`) | Pass | Whole disk, custom partitioning, LUKS2 root/home, encrypted swap |
| Boot & UKI (`tests/test_phase6_boot_security.py`) | Pass | MOK enrollment, UKI assembly, TPM 2.0 PCR attestation, TPM LUKS sealing |
| Hardware & Wi-Fi (`tests/test_phase5_hardware_config.py`) | Pass | Roaming, enterprise 802.1X, MAC randomization, `grintion-doctor --fix` |
| Security hardening (`tests/test_phase8_security_hardening.py`) | Pass | AppArmor profiles, sandbox, auditd logging, file integrity (`grintion-integrity`) |
| Bare-metal fleet (`tests/test_phase9_validation.py`) | Pass | Verified against test lab matrix (`docs/HARDWARE-LAB.md`) |
| Performance tuning (`tests/test_phase10_performance_polish.py`) | Pass | ZRAM service, boot optimizations, tour, and completions |

## What is explicitly not claimed or out of scope

The following items are intentionally outside the scope of Grintion-OS 0.10.0:
- Pre-enrolled Microsoft 3rd-Party UEFI CA shim (Secure Boot uses user-enrolled MOK keys).
- ARM64 or non-x86_64 CPU architectures (build system is x86_64-specific).
- An independent, third-party commercial security audit.
- Bundled desktop environments on the minimal base ISO (available on-demand via `grintion-desktop`).
