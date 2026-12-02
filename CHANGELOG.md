# Changelog

All notable changes to **Grintion-OS** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.24.1] - 2026-12-02

### Changed

- **Package downloads prefer IPv4.** The image ships `/etc/gai.conf` with
  `precedence ::ffff:0:0/96 100`. The pinned Arch Linux Archive host answered
  over IPv6 but stalled on the paths measured here, while IPv4 delivered the
  same package; `/etc/gai.conf` orders the getaddrinfo result that pacman's
  libcurl uses. IPv6 is still used when a host has no IPv4 address.
- **Wi-Fi power saving is disabled while the supervised Wi-Fi service runs.**
  Driver power saving parks the radio between beacons and cut sustained
  throughput on many cards; the live image downloads whole desktops over that
  link. The service now sets `power_save off` and logs when a driver rejects it.
- **`grintion-shield` scans only the bytes appended to a log.** The runit
  service re-read and re-matched the entire auth log every 30 seconds, so the
  cost grew with the log for the life of the boot. It now resumes from a saved
  inode and byte offset, carries a record split across two scans, and keeps
  failure counts across scans so an attacker sending one attempt per cycle
  still reaches the ban threshold. A log rotation or truncation resets the
  offset and counts. Measured on a 124.8 MB log: 2.58 s for the first scan and
  0.12 s for later scans (previously the full scan cost on every cycle).

### Tests

- Added regression coverage for incremental, split-line and unterminated-tail
  shield scans, the Wi-Fi power-save setting and the IPv4 preference in
  `/etc/gai.conf`.
- `./build/check.sh`: **359 passed**, 0 failures (the 0.24.0 tree reported 354).

## [0.24.0] - 2026-12-01

### Added

- **USB mass-storage blocking is enforced, not reported from a flag.**
  `grintion-usb block-data` installs a udev rule for USB mass-storage
  interfaces, writes a USBGuard interface-class block policy, deauthorizes
  already-connected storage, and enables the supervised USBGuard service.
  Status and compliance checks require the udev rule, the USBGuard policy and
  the device authorization state to agree before reporting enforcement.
- **Build inputs are independently pinned.** `build/kernel.sh` verifies
  kernel.org's signed `sha256sums.asc` with the pinned autosigner key and
  fingerprint before comparing the downloaded tarball, and
  `build/make-rootfs.sh` verifies the cached pacman sync databases against
  `config/pacman-db.sha256`. Package archive provenance (`repository`,
  `signature_verified`, `verified_at`) is recorded in package journals and
  generations.
- **Audit regressions now have direct tests.** New tests cover provenance,
  audit-rule parity, signed kernel/database pins, installed resolver cleanup,
  serial opt-in, USB enforcement and the complete test gate.

### Changed

- **The serial console is opt-in.** Installed Limine entries carry
  `grintion.serial=1` only when `--serial` is requested; otherwise they expose
  `console=tty0` only. The live ISO retains its serial console for automated
  QEMU tests.
- **Package management stages and verifies the complete plan.** `garb` loads
  pins and holds before resolving a transaction, applies both policies to
  dependencies and `install --upgrade`, verifies every archive before the first
  commit, and records a failed transaction as `failed` with a `partial` flag.
  Generation rollback restores changed content from a cached archive whose
  SHA-256 matches the recorded generation, or from a signed index naming the
  same digest, and refuses when the exact archive is unavailable. Cached
  indexes are checked for schema, expiry, replay and signature on every load.
- **Desktop and boot helpers are target-root aware.** Desktop profiles are
  parsed as data instead of sourced, service/greeter accounts are written to
  the mounted target's passwd/group/shadow/gshadow, and ownership repairs
  resolve IDs from the target. The watchdog follows the enabled network
  backend, `doctor`/`selfheal` only treat a pacman targeting this root as
  holding `db.lck`, `/run/dhcpcd` is created after the `/run` tmpfs mount, and
  `pointer-sync` requires a positive VM DMI signature before suppressing a
  relative pointer.
- **The default gate discovers every test module.** `build/check.sh` runs every
  `tests/test_*.py` instead of a partial explicit list, and `make test-all`
  names and runs the separate UEFI, framebuffer, network and persistence gates.

### Removed

- The unused `--recovery-partition` and `--recovery-size` installer options.
  The installer never formatted or populated that partition; the marked
  `(recovery)` boot entry and installed-initramfs rescue shell remain.

### Fixed

- **Installer safety.** `--keep-home` requires an existing home partition,
  `--encrypt-home` requires a separate home, the flags cannot be combined on an
  existing home, Btrfs rejects `--home-size`, encryption/layout arguments are
  validated before partitioning, and Secure Boot is a dry-run warning. Linux
  EFI loaders are detected alongside Windows Boot Manager. The normal recovery
  entry carries `grintion.recovery=1`.
- **Accounts and desktops.** `grintion-config user add` writes a complete
  passwd/group/shadow/gshadow account, allocates a UID/GID, honors `--groups`
  and owns the home directory. Desktop uninstall keeps base/shared packages and
  the display manager while another desktop exists, target-root PAM and
  service accounts are written into the target, profiles are parsed without
  execution, and GNOME/Sway/audio fallbacks report and behave correctly.
- **Network profiles.** SSIDs are hex-encoded on disk, profile slugs and
  control characters are validated, saved-network JSON is escaped,
  NetworkManager conflicts are refused, metered links map correctly, status no
  longer invents interfaces, and the DNS leak test reports `tested: false` with
  exit 2 instead of a false pass. Installed systems remove public fallback DNS;
  the live image may use it.
- **Audit, integrity and SBOM output.** Vulnerability conditions support exact
  comparisons and ranges and fail closed on unsupported syntax; provenance is
  `unknown` unless recorded; CycloneDX uses a real UUID and `NOASSERTION`;
  AppArmor compliance uses the real enforce count; integrity reports UID/GID
  changes; and generated audit rules match the shipped ruleset.
- **Boot and service edges.** Installed initramfs includes the recovery
  decision/halt applets, boot-health selects and syncs only marked recovery
  entries, service health exits 2 when `sv` is unavailable, timezones are
  validated, and watchdog, snapshot, disk and persistence labels handle
  target-root and overlay layouts correctly.
- **Documentation and claims.** README, install, recovery, security, roadmap,
  diagnostics, package, build and verification text now describe the shipped
  USB, DNS, serial, recovery, desktop and test behavior. The historical desktop
  rendering section points to current verification evidence.

### Security

- Removed public fallback resolvers from installed systems and self-heal.
- Password setup tries yescrypt first and warns before falling back to SHA-512.
- The fallback nftables policy restricts inbound ICMP to echo,
  destination-unreachable, time-exceeded and parameter-problem.
- The shield and USBGuard reporting paths distinguish policy present from
  service active, and audit rules cover identity, privilege, modules, mounts,
  ptrace, BPF, namespaces, file handles, PAM, firewall and the package database.

### Tests

- Added behavior coverage for cached-index expiry, stale-cache rollback refusal,
  content restoration, staged-plan failure, pins/holds through dependencies and
  upgrades, target-root account provisioning, profile parsing without code
  execution, watchdog backend selection, root-aware pacman locks, `/run`
  ordering, USB enforcement, signed build inputs, resolver cleanup, audit-rule
  parity, serial opt-in and the VM DMI pointer guard.
- `./build/check.sh` runs every discovered `tests/test_*.py` module; the 0.24.0
  tree reports **354 passed**.

## [0.23.2] - 2026-11-30

### Fixed

- **The installer refuses requests that would destroy an existing home.**
  `--keep-home` now requires an explicit existing home partition
  (`--custom --home-part`), `--encrypt-home` requires a separate home
  partition, the two flags cannot be combined on a home that already exists,
  and `--home-size` is rejected on Btrfs instead of pretending `@home` has an
  independent size. Recovery size, total layout and all partition arguments
  are validated before `parted` writes a disk label. Secure Boot is a warning,
  not a failure, in `--dry-run`. The normal `(recovery)` Limine entry now
  carries `grintion.recovery=1`.
- **Desktop uninstall can no longer remove the machine's base system.**
  `grintion-desktop uninstall` keeps base/shared packages (`util-linux`,
  `linux-firmware`, NetworkManager, PipeWire, polkit, xorg, dbus and seatd) and
  requires `--force` to remove them, keeps the display-manager link and its
  shared packages while another desktop is installed, and stops instead of
  deleting session files when `pacman` fails.
- **Account and service administration now does what it reports.**
  `grintion-config user add` allocates a UID/GID in `1000..65533`, writes
  passwd/group/shadow/gshadow, honors `--groups`, copies skel and owns the home
  directory. Timezones are validated against zoneinfo, and service links under
  `GRINTION_ROOT` are target-absolute. `grintion-service health` exits 2 when
  `sv` is unavailable and enabled services exist.
- **Network profiles are handled as data, not shell paths.** Saved-network
  files use hex-encoded SSIDs, SSIDs and credentials reject control characters,
  profile names are validated, saved-network JSON is escaped, `forget-network`
  matches the stored SSID, status no longer invents an interface row, and
  starting the base network beside NetworkManager is refused. The DNS leak
  test no longer reports a constant PASS: without a real probe it reports
  `tested: false` and exits 2.
- **Audit, integrity and package tools stop overstating their results.**
  Vulnerability conditions support `< <= = == != > >=` and ranges and fail
  closed on unsupported syntax; provenance reports `unknown` unless it was
  recorded; CycloneDX uses a real UUID and `NOASSERTION` for unknown licenses;
  AppArmor compliance uses the real enforce count; integrity reports UID/GID
  changes. `garb` enforces pins, compares release bumps as upgrades, refuses to
  overwrite the trust anchor without `--force`, uses an exact cache match for
  downgrades and reports the distribution version.
- **Recovery and boot edges are closed.** The installed initramfs now includes
  `grep`, `poweroff` and `reboot`; boot-health selects only entries carrying
  `grintion.recovery=1` and syncs the fallback Limine config; persistence step
  labels are no longer duplicated; the fallback nftables policy accepts only
  the intended ICMP types.

### Security

- **USB and compliance text now describe the shipped behavior.** New devices
  still require authorization by default, but mass-storage blocking is not
  implemented; the CLI, security profiles, compliance detail, README and
  hardening/roadmap docs no longer claim otherwise.
- **False assurances were removed rather than papered over.** The DNS leak test
  does not claim a pass it did not perform, and the audit no longer marks
  provenance or signature state as verified when it was not recorded.

### Tests

- Added `tests/test_audit_fixes.py` for installer refusals and layout checks,
  desktop uninstall protection, saved-network encoding, config user creation,
  ownership integrity, scanner operators, SBOM metadata, package pins and
  boot-health fallback selection.
- `build/check.sh` now includes `tests/test_vm_pointer.py` and the new audit
  regression tests. `./build/check.sh` and the full pytest suite both report
  **336 passed**.

## [0.23.1] - 2026-11-28

### Fixed

- **A desktop pre-install no longer reports "NOT installed" while the retry
  fails the same way.** `grintion-desktop` now identifies a running `pacman`
  by the root it targets (`--root`/`--sysroot`) instead of by process name, so
  a transaction for a different root cannot keep this root's `db.lck` in
  place; it waits for a transaction that really holds the lock instead of
  burning three identical attempts; it retries with the sync databases shipped
  in the image when `pacman -Sy` cannot reach the mirror; and the advisory
  package-mirror preflight is a warning, so a mirror that rejects the Range
  probe no longer aborts an install that would have worked. The install also
  verifies the session command the greeter launches
  (`startplasma-wayland`, `startxfce4`, `startlxqt`, `sway`, `i3`), so a
  transaction that leaves it missing is reported instead of printed as a
  success. The `garb` fallback no longer receives the package list twice.
- **`grintion-install` offers LXQt in the guided wizard and explains a failed
  desktop pre-install.** The summary prints the failing lines of
  `/var/log/grintion-desktop.log` from the target instead of only
  `NOT installed`, and the wizard's desktop menu now matches `garb`,
  `grintion-desktop` and the documented install path (`none`, `xfce`, `lxqt`,
  `i3`, `sway`, `kde`).

### Tests

- `./build/check.sh`: **307 passed**, 0 failures; shell syntax, shellcheck,
  Python compilation, documentation links, executable bits, tracked-binary
  hashes and staged-rootfs checks passed. The full pytest suite reports
  **313 passed**.
- `tests/test_system_tools.py` covers the root-aware lock handling, the
  lock-wait deadline, the `pacman -Sy` fallback, the advisory preflight, the
  verified session commands and the guided-wizard LXQt option.
- The updated `grintion-desktop` was run against the real 0.23.0 rootfs in a
  container with a stub package manager: `lxqt`, `sway`, `kde`, `xfce` and
  `i3` all returned 0. A lock held by a pacman targeting another root was
  cleared; a lock held by a pacman targeting this root was preserved and
  reported after the wait.
- No live Arch mirror transaction was completed in the build sandbox
  (`archive.archlinux.org` transferred at roughly 10 KiB/s), so a full
  multi-gigabyte desktop download was not rerun for this release. The
  transaction, lock and post-install paths were exercised against the real
  image instead.

## [0.23.0] - 2026-11-27

### Changed

- **Privacy is the default, and it is designed to stay usable.**
  `etc/sv/network/run` now derives a stable random MAC from a per-install seed
  (`/var/lib/grintion/privacy/mac-seed`) and applies it before DHCP, and
  `etc/sv/wpa_supplicant/run` sets one derived address per SSID on the
  interface before association with randomized pre-association scans (the
  widely supported interface path, not wpa_supplicant's version-dependent
  `mac_addr=3`). The hardware
  address and vendor OUI are hidden, but DHCP reservations, captive portals and
  switch port-security keep working across reboots. `mac_randomize = true` opts
  into a fresh address every boot and `false` restores the hardware address;
  `network set-mac-randomization IFACE <stable|random|off>` edits the setting,
  and now updates `[wifi]` for the wireless interface instead of a dead
  `[interface wlan0]` section. Interactive history moved to a per-user
  `/dev/shm` directory (`0700`/`0600`) through the new
  `etc/grintion/privacy.lib.sh`, sourced by
  `/etc/profile.d/90-grintion-privacy.sh` and `/etc/bash.bashrc`: terminals
  share it and `history` works, but nothing is written to disk and reboot
  clears it; if `/dev/shm` is not a tmpfs, history is disabled. The same
  RAM-backed directory now holds the state of Vim (including swap files),
  Python's readline history, Node's REPL, `sqlite3`, `psql`, `mysql`,
  `redis-cli` and `gdb`, so those tools remain usable without writing history
  dotfiles or swap files to disk.
- **DHCP and IPv6 stop leaking stable hardware identifiers.** `dhcpcd` no
  longer sends the machine hostname and ignores a server-supplied `host_name`;
  the sysctl profile uses RFC 7217 stable-privacy interface identifiers
  (`addr_gen_mode=3`) so SLAAC addresses do not embed the hardware MAC. The
  `wpa_supplicant` service runs with `-q` and logs only the interface, so
  `/var/log/wpa_supplicant.log` is not a record of every SSID/BSSID used.

### Security

- **`drop_inbound` no longer answers every ICMP type.** It accepts
  `echo-request`, `destination-unreachable`, `time-exceeded` and
  `parameter-problem` only, so timestamp and address-mask queries cannot
  disclose uptime or network layout.
- **`[interface ...]` sections are read correctly by the boot service.**
  `network_conf_get` accepts the bare interface name and the `interface <name>`
  spelling, and `network_interfaces` returns the device name, so per-interface
  `mode`, `static_ip`, `dns` and `mac_randomize` keys are applied instead of
  being silently ignored.
- **`network set-mac-randomization` and `set-metered` no longer drop the rest
  of the interface section.** Both edit only their own key, so enabling one
  toggle no longer resets a static address or the other setting.

### Tests

- Added `tests/test_privacy_defaults.py` for the shipped RAM history profile
  (shell, Vim and common tools), its fail-closed disk fallback, default-on MAC
  randomization and its opt-out, the DHCP hostname policy, IPv6 stable-privacy
  identifiers, network config preservation, and the narrowed ICMP rules. The
  release-tool test now requires the `privacy-defaults` posture check.

## [0.22.3] - 2026-11-26

### Fixed

- **Installed `tty1` login prompt no longer gets pushed to wrong lines or
  corrupted by boot/service output.** `etc/sv/agetty-tty1/run` now resets
  `tty1` line discipline (`stty sane opost onlcr`), clears early boot/LUKS
  output and sets UTF-8 mode on its first start per boot, `etc/runit/1` passes
  `-e` to `sysctl -p` so unsupported optional keys in `99-grintion.conf` do
  not emit warnings onto `tty1`, and stage-2 services (`boot-health`, `local`,
  `grintion-shield`, `cryptswap`, `watchdog`, `bluetoothd`, `usbguard`, `cupsd`)
  redirect output to `/var/log/` instead of writing to `/dev/console`.
  `boot-health`, `timesync`, and `airgap` also trap `TERM`/`INT` around `sleep`
  so `poweroff`/`reboot` exits cleanly without stalling `etc/runit/3`.
- **Desktop and package installs no longer stall or fail with `unable to lock
  database`.** `bin/garblib/progress.py` now recurses into pacman 7's
  `download-*` temporary subdirectories and tracks `/var/lib/pacman/sync`
  database growth so active downloads are never misclassified as stalled, and
  clears stale `var/lib/pacman/db.lck` if the watchdog stops a stuck child.
  `grintion-desktop`, `grintion-driver-select`, `garb`, `grintion-selfheal`,
  and `grintion-doctor --fix` also remove stale `db.lck` files when no `pacman`
  process is running, and `grintion-desktop` normalizes root-joined log/cache
  paths (fixing `//var/log/grintion-desktop.log`).
- **LUKS2 installer self-test now passes for zstd-compressed initramfs
  images.** `bin/verify-install` used `gzip.open()` on `initramfs-install.img`,
  which is compressed with `zstd`, causing every LUKS2 install to report
  `self-test: FAILED`. `initramfs_has_cryptsetup` now detects zstd, gzip, xz,
  and raw cpio images.
- **Installed `ext4` filesystem check (`e2fsck`) no longer gets skipped in
  early boot.** BusyBox `blkid` inside `initramfs-install.img` ignores
  `-o value -s TYPE` and outputs `TYPE="..."` pairs; `init/install-init` now
  parses both forms reliably.
- **Custom / manual partitioning (`grintion-install --custom` / `--tui`)
  validates devices before formatting.** The guided TUI now filters out whole
  disks, optical media, and zram when listing available partitions (offering to
  switch to automatic disk mode when no partitions exist), validates all custom
  partition paths (rejecting `/dev/sr*`, `/dev/zram*`, `/dev/loop*`, whole disks,
  non-block paths, read-only/mounted devices, and duplicates) before Step 2,
  activates custom swap partitions even when `--swap-size` is `0`, detects
  existing `/home` filesystem types under `--keep-home`, and passes the ESP's
  actual parent disk and partition number to Limine and `efibootmgr`.

### Tests

- Added regression coverage in `tests/test_progress.py` and
  `tests/test_system_tools.py` for pacman 7 `download-*` tracking, stale
  `db.lck` cleanup on stall, zstd LUKS2 `verify-install`, `tty1` console
  hygiene, `sysctl -e -p`, custom partition validation, and BusyBox `blkid`
  parsing.

## [0.22.2] - 2026-11-26

### Fixed

- **KDE Plasma and the other desktop profiles now appear immediately after
  `grintion-desktop install`.** SDDM's Wayland session drop-in is written
  before `display-manager` is enabled, seatd is enabled first, and a display
  manager that is already running (LightDM from XFCE/LXQt, or SDDM) is
  restarted once the install succeeds, so it no longer keeps the session
  configuration it read at startup. Installing KDE on a system running LightDM
  previously kept the old greeter and KDE never appeared until a manual
  reboot; the same ordering bug affected every profile that switches the
  display manager.
- **The installer no longer enables a display manager after a failed desktop
  pre-install.** A partial KDE transaction could leave SDDM on disk without
  the Wayland wrapper; enabling the service booted into a greeter whose
  session died with `Could not create wayland socket`. The system now stays
  console-only and tells the user to finish with `grintion-desktop`.
- **The live and installer chroot always has a resolver.** `/etc/resolv.conf`
  now ships fallback nameservers and `grintion-install` copies a nameserver
  from `/etc/resolv.conf.head` when the live file has none. A live boot whose
  DHCP lease is not written yet no longer fails the KDE download with
  `Resolving timed out after 10000 milliseconds`.

### Tests

- Desktop-profile and installer tests cover SDDM-before-service ordering, the
  display-manager restart, failed-pre-install gating and the chroot resolver
  fallback.

## [0.22.1] - 2026-11-25

### Fixed

- **Package downloads no longer sit at `0 B / <total>` while data arrives.**
  pacman 7.1.0 prints `%s` as `0` for every package resolved from a sync
  database, so the transaction plan discarded the download size and
  `grintion-pkg-progress` treated a multi-gigabyte transaction as having no
  measurable bytes. The plan now recovers `%CSIZE%` from the seeded
  `var/lib/pacman/sync/<repo>.db` databases, keeps `%s` as the fallback and
  counts bytes actually written (including `.part` files) when a size is
  unknown. If a size cannot be recovered, the line reports the bytes received
  and the transfer rate instead of a false percentage or `0 B / total`.
  Measured on the KDE profile against the pinned snapshot: 585 of 591 packages
  reported `%s = 0` and the total read 12.7 MiB; the corrected plan reports
  1.18 GiB with no unknown sizes.
- **A slow desktop pre-install no longer ends in a console-only system.** The
  zero-size plan also blinded the five-minute no-progress watchdog, so a
  healthy KDE, LXQt or other desktop transaction could be stopped and the
  installer would still finish without a display manager. The watchdog now
  treats growth of the package cache as activity, and the installer verifies
  that the target's `/var/service/display-manager` runit link exists after the
  chroot pre-install, recreating it when the service is present and reporting
  the desktop as not ready otherwise.

### Tests

- `./build/check.sh`: **281 passed**, 0 failures; shellcheck, Python
  compilation, documentation links, executable bits, provenance and
  staged-rootfs checks passed.
- `tests/test_progress.py` covers sync-database size recovery for zero-`%s`
  plans, `.part` byte counting when the size is unknown, and a CLI run that
  shows received bytes instead of `0 B /`.
- The final ISO was built from release commit `ea1bae7`: 152,895,488 bytes,
  SHA-256 `27ea95410fb3a96ebdbe9732a422f61b536e3c8e10956d6569f64aa3f80c3714`.
- `bin/release-audit artifact`: **38 ok, 0 warn, 0 fail, 1 info**; checksum,
  `BUILD-INFO` commit `ea1bae7`, kernel and initramfs hashes, 0.22.1 Limine
  entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177
  AppArmor files and the LUKS2 persistence path verified.
- BIOS and UEFI live boot passed on the final ISO: root shell, kernel release,
  DHCP, network service, live marker, nftables input chain, six AppArmor
  profiles, sudo, `DOCTOR_RC=0`, runtime audit `AUDIT_RC=0` and the
  framebuffer console.
- BIOS and UEFI installer/installed-system reboot tests passed: 0.22.1 was
  installed to an 8 GiB QEMU disk, booted from the target disk, and verified
  ext4, UUID fstab, DHCP, seatd, udev, sudo, yescrypt and installed marker.
- No end-to-end desktop pre-install was run in QEMU for this release. The size
  recovery and unknown-size paths are covered by `tests/test_progress.py`, the
  KDE plan against the pinned snapshot measured 1.18 GiB with no unknown
  sizes, and the display-manager link repair is covered by code inspection and
  the shared desktop-profile tests.

## [0.22.0] - 2026-11-25

### Added

- **A real network lockdown for the `air-gapped` profile.** `grintion-security
  set air-gapped` now enables `/etc/sv/airgap`, which holds every non-loopback
  interface down, flushes its addresses, soft-blocks all radios and re-checks
  the links every five seconds. Compliance verification additionally requires
  the nftables output chain to be `policy drop`, the service link and runtime
  state to be present, and no non-loopback interface to be up. The service is
  linked in installations created with `--security-profile air-gapped`;
  switching to a networked profile stops it, restores the previously unblocked
  radios and restarts the linked network service. A later failed control rolls
  the lockdown back with the rest of the profile.

### Fixed

- **VM sessions no longer come up silent when no D-Bus session bus exists.**
  `grintion-audio` now starts a private bus for WirePlumber when Sway or a bare
  X session did not, reuses it within the user's runtime directory, waits for
  the PipeWire and Pulse sockets instead of trusting a stale socket, and
  unmutes the default PipeWire sink after WirePlumber publishes it. The LightDM
  session wrapper validates an inherited `XDG_RUNTIME_DIR` and falls back to
  its private directory when the path is missing or owned by another user. The
  VM guide now documents QEMU's `pipewire`, `pa` and `alsa` host-audio
  backends, plus the VirtualBox/VMware audio settings and guest mute checks.

### Tests

- `./build/check.sh`: **278 passed**, 0 failures; shellcheck, Python
  compilation, documentation links, executable bits, provenance and
  staged-rootfs checks passed.
- The final ISO was built from release commit `b845757`: 152,907,776 bytes,
  SHA-256 `bd95e9dba047aa5941ff26e15693e16e490ca82101158e21eb0f5a127b557a9d`.
- `bin/release-audit artifact`: **38 ok, 0 warn, 0 fail, 1 info**; checksum,
  `BUILD-INFO` commit `b845757`, kernel and initramfs hashes, 0.22.0 Limine
  entries, 12 set-ID paths, no baked SSH host keys, 42 audit rules, 177
  AppArmor files and the LUKS2 persistence path verified.
- BIOS and UEFI live boot passed on the final ISO: root shell, kernel release,
  DHCP, network service, live marker, nftables firewall, AppArmor, sudo,
  `grintion-doctor` (`DOCTOR_RC=0`), runtime audit (`AUDIT_RC=0`) and the
  framebuffer console.
- BIOS and UEFI installer/installed-system reboot tests passed: 0.22.0 was
  installed to an 8 GiB QEMU disk, booted from the target disk, and verified
  ext4, UUID fstab, DHCP, seatd, udev, sudo, yescrypt and the installed marker.
- The air-gap service and profile transitions are covered by focused tests with
  simulated `ip`, `nft`, `sv` and `rfkill` commands. No live air-gapped VM
  network test was run for this release.
- The VM audio helper changes are covered by focused tests. This release did
  not repeat a host-audio playback probe on a full desktop install.
- No bare-metal install, independent third-party audit or signed release was
  performed; verify the SHA-256 before use.

## [0.21.0] - 2026-11-22

### Added

- **A Grintion progress UI for installs instead of pacman's output.**
  `grintion-install`, the desktop pre-install, and delegated
  `garb install`/`upgrade`/`remove`/`update` transactions now share
  `grintion-pkg-progress`. It resolves the transaction first, then shows a
  phase line (`Downloading packages...`, `Installing packages...`, `Running
  post-transaction hooks...`), package count and total size, an ASCII progress
  bar, downloaded bytes, transfer rate, ETA, and the active package. The full
  pacman transcript is kept in the log for failures, but its `::` lines are no
  longer the console output. The installer adds a target summary banner and
  eight numbered phases, and uses an elapsed-time spinner for the root copy.
  The UI is used automatically on a TTY; set `GRINTION_PROGRESS=1` to force it
  for captured output and `GRINTION_PROGRESS=0` to disable it.

### Fixed

- **A dead package connection no longer looks like a seven-hour install.**
  The live report showed `:: Retrieving packages...` unchanged after seven
  hours. The image disables pacman's low-speed cutoff so a genuinely slow
  archive transfer can finish, but that also removed the only bound on a
  connection that stops sending bytes. `grintion-desktop` now resolves one
  real package URL from the seeded database and requests its first kilobyte
  with a 10-second connect and 30-second total deadline before starting the
  transaction. The shared progress renderer streams the live download size,
  rate, percentage and ETA, warns once when the measured rate would need hours,
  and stops pacman when neither the package cache nor the log changes for five
  minutes. Completed downloads stay in the cache, the
  installer records the desktop as not installed, and the base system remains
  bootable and can retry with `sudo grintion-desktop install kde`.

### Tests

- `./build/check.sh`: **277 passed**, 0 failures; shellcheck, Python
  compilation, documentation links, executable bits and provenance checks
  passed.
- `tests/test_progress.py` covers byte/rate/ETA formatting, transaction
  planning, hiding raw pacman output, the no-progress stall exit (`124`), and
  the forced `garb` progress path.
- The final ISO was built from commit `5505167`: 152,899,584 bytes, SHA-256
  `3915962405e71959705aa8bc2cf80c561a19f76345bcf99aa172b6b5d757d590`.
- `bin/release-audit artifact`: **38 ok, 0 warn, 0 fail, 1 info**.
- BIOS and UEFI installer/installed-system reboot tests passed on the final
  ISO, including the `[1/8]`–`[8/8]` installer phases and installed-system
  verification. See [docs/VERIFICATION.md](docs/VERIFICATION.md).
- A non-destructive bare-metal host probe on a Lenovo IdeaPad Flex 5 16ABR8
  verified HCL coverage and driver/firmware selection; no disk was changed.

## [0.20.0] - 2026-11-21

### Added

- **Laptop vendor support matrix for seven vendors.** `etc/grintion/laptop-support.json`
  recognizes Lenovo (ThinkPad, ThinkBook, IdeaPad, Legion, LOQ, Yoga, V/Slim),
  HP (EliteBook, ProBook, ZBook, Dragonfly, Pavilion, Envy, Spectre, OMEN,
  Victus), Dell (Latitude, Vostro, Inspiron, XPS, Precision, G-Series,
  Alienware), Acer (Aspire, Nitro, Predator, Swift, Spin, TravelMate, Extensa,
  ConceptD), Asus (ZenBook, VivoBook, ProArt, ROG, TUF, ExpertBook), MSI
  (Prestige, Modern, Creator, Katana, Raider, Stealth, Vector and related
  series) and Samsung (Galaxy Book, Notebook, Odyssey, Galaxy Chromebook and
  older series). Matching uses DMI aliases and product-family globs.
- **Automatic laptop hardware support.** `grintion-driver-select` now reads DMI,
  matches the vendor profile, loads available vendor ACPI/WMI/EC modules and
  writes them to `modules-load.d`. It adds `alsa-ucm-conf` for detected audio
  and `sof-firmware` for Intel HDA/SOF controllers. A combined pacman failure
  is retried package-by-package so one missing optional package cannot block
  Wi-Fi firmware installation.
- **Wi-Fi, storage, audio and port kernel coverage.** The hardened fragment now
  includes additional Realtek rtw88/rtw89 and MediaTek mt76 adapters, Atheros
  ath9k, Broadcom brcmfmac PCIe/SDIO/USB, NVMe/SATA/UFS/SDHCI/RTSX card
  readers, USB4/Thunderbolt/Type-C UCSI and DisplayPort alternate mode, Intel
  SOF from Tiger Lake through Panther Lake, SoundWire Intel/AMD, AMD ACP3x/5x/6x,
  USB/2.5GbE Ethernet, Bluetooth, I2C HID multitouch and pin control.
- **Vendor platform drivers.** ThinkPad ACPI/LMI, IdeaPad, Dell
  laptop/WMI/SMBIOS, HP WMI/accelerometer, Acer WMI/wireless/thermal, ASUS
  WMI/notebook, MSI EC/WMI/platform and Samsung laptop drivers are modules in
  the kernel contract.
- **HCL family matching and feature reporting.** `grintion-hcl` now supports
  product wildcards, reports the matched laptop family, and adds boolean
  Wi-Fi/storage/audio/ports/Ethernet detection. Class-level defaults cover
  unlisted Wi-Fi, NVMe/SATA/SAS, audio, USB/USB4, card-reader, Ethernet and
  GPU controllers when the class driver is present.
- `tests/test_laptop_hardware_support.py` covers all seven vendors, non-laptop
  rejection, HCL wildcard matching, manifest writing, the per-package retry
  after a failed combined transaction, and the kernel contract.

### Changed

- `grintion-hwinfo` reports the DMI chassis type/form factor and shares the
  split-firmware package mapping with `grintion-driver-select`.
- Modalias resolution uses a literal-prefix prefilter and firmware results are
  cached, avoiding an O(devices × modules.alias) scan on a full module tree.
- `docs/HARDWARE-FIRMWARE.md` documents the vendor matrix, automatic install
  path, kernel coverage and firmware package licensing.

### Tests

- `make check`: **270 passed**, 0 failures; shellcheck, Python compilation,
  documentation links, executable bits, tracked-binary hashes and staged-rootfs
  checks passed.
- The kernel fragment was merged over the pinned 6.12.114 `.config` and passed
  `build/check-kernel-config.sh` with **377 options checked**. The release build
  produced a 152,870,912-byte ISO.
- `grintion-release-audit artifact`: **38 ok, 0 warn, 0 fail, 1 info**.
- BIOS and UEFI installer/installed-system reboot tests passed: 0.20.0
  installed to an 8 GiB QEMU disk, booted from the target disk, and verified
  ext4, UUID fstab, DHCP, seatd, udev, sudo, yescrypt and the installed marker.
- A non-destructive bare-metal host probe ran on a Lenovo IdeaPad Flex 5
  16ABR8 (DMI `LENOVO 82XY`, Ryzen 7 7730U, MT7921 Wi-Fi, TPM 2.0).
  `grintion-hcl`, `grintion-hwinfo` and `grintion-driver-select` returned valid
  JSON; HCL reported the Lenovo family as supported with Wi-Fi, storage, audio,
  ports, USB and card-reader coverage. The built kernel contains `mt7921e`,
  `amdgpu`, `ideapad-laptop`, `think-lmi`, `thinkpad_acpi`, `snd-pci-acp6x`
  and `sdhci-pci`.

### Artifact

- ISO: `output/grintion-os-x86_64.iso`, 152,870,912 bytes (146 MiB)
- SHA-256: `4d329fbc74856d21674242286327cb4e15cc8fde11be330ce46658cc04903a63`
- `BUILD-INFO` source commit: `ddce17a`
- Kernel: `6.12.114-grintion`, 13,530,112 bytes, SHA-256
  `0928afb92a4712197f640a8650c54dd3fce80d77d935af48ef53e217a6c6d977`
- Live initramfs: 135,483,388 bytes, SHA-256
  `291543adadd5f10961daebfce11eb03907035e8c163db2fec32236b31c5f8210`
- Installed initramfs: 5,980,658 bytes, SHA-256
  `fd2f652234d2249b2e6d68fe061bf2a5ee17d64d86310781cae4c4e223ec1946`
- Boot: x86_64 BIOS and UEFI (Limine 8.7.0)
- No release signing key was available; verify the SHA-256 before use.

### Limitations

- No bare-metal installation or reboot was performed. The physical host was
  probed only; repartitioning and rebooting it would destroy the working
  system. Bare-metal install evidence remains tracked in
  `docs/HARDWARE-LAB.md`.
- The vendor matrix is driver/package support, not a per-model physical
  verification claim.
- `grintion-release-audit` is an automated audit, not an independent
  third-party security review.

---

## [0.19.0] - 2026-11-16

### Added

- **Encrypted live persistence is the default.** `grintion-persist` creates a
LUKS2 container (AES-XTS-512, Argon2id) labelled `GRINTION_PERSIST` with an
inner ext4 overlay filesystem. The live init prompts for the passphrase, opens
the container, and mounts it `nosuid,nodev`; three failed attempts fall back to
a RAM overlay instead of mounting ciphertext. `--no-encrypt` preserves plain
ext4 for existing media.
- **Independent release audit.** `grintion-release-audit artifact` re-derives
the ISO checksum, `BUILD-INFO` hashes, boot command lines, set-ID allowlist,
SSH host-key hygiene, AppArmor profiles, audit policy and encrypted-persistence
init code from the released ISO. `grintion-release-audit runtime` audits the
running system. It is an automated audit, not a third-party review.
- `make test-persist` creates encrypted persistence, reboots, unlocks it and
verifies a marker survives; `make audit-release` runs the artifact audit. The
QEMU CI job runs both.

### Changed

- Version metadata and current-facing documentation moved to 0.19.0.
- `grintion-persist` reads the passphrase through stdin and never accepts it as
a command-line argument. Plain ext4 persistence is now opt-in.

### Fixed

- `init/live-init` detects LUKS2 labels that `blkid -L` does not return, creates
`/dev/mapper/control` before `cryptsetup`, prompts on the serial or configured
console, and falls back to a RAM overlay when the passphrase is rejected.
- The static gate now includes the independent-audit tests.

### Security

- Live persistence no longer stores the overlay upper layer in plaintext by
default. Losing the passphrase loses the overlay, and the live init never
mounts ciphertext as plain ext4.
- `grintion-release-audit` checks the released artifact rather than trusting
the build tree, and the boot test runs its runtime mode before `poweroff`.

### Tests

- `make check`: **263 passed**, 0 failures; shellcheck, Python compilation,
  documentation links, executable bits and staged-rootfs checks passed.
- `make iso`: passed; required commands installed, AppArmor profiles parsed,
  and a 148,439,040-byte ISO produced.
- `bin/release-audit artifact`: **38 ok, 0 warn, 0 fail, 1 info** on the
  released ISO, covering the checksum, `BUILD-INFO`, boot entries, set-ID
  allowlist, SSH keys, system binaries, audit rules and persistence unlock.
- BIOS and UEFI live boot passed; `grintion-release-audit runtime` returned
  `AUDIT_RC=0` in both modes.
- Encrypted persistence passed across three boots: LUKS2 creation, early-boot
  unlock, overlay mount from `/dev/mapper/grintion-persist`, and a marker that
  survived the next reboot.
- BIOS and UEFI installer/installed reboot passed: 0.19.0 installed, booted
  from the target disk, logged in, obtained DHCP and verified the installed
  marker.
- New regression coverage checks the LUKS2 persistence path, live-init unlock,
  the audit helper parsers and the set-ID allowlist contract.
- No bare-metal hardware test and no independent third-party audit were
  performed.

### Release artifact

- ISO: `grintion-os-x86_64.iso`, 148,439,040 bytes (142 MiB), SHA-256
  `43874b837a1bfafae3661ebfd9476f1d51ea0c5a15f64ef2b9e8b1cf87339aa6`.
- `BUILD-INFO` source commit: `ec3c3ab`.
- Live initramfs: 131,222,137 bytes, SHA-256
  `a4881e79a8d3a73844de4bcb13663b165a7a237329c4a8ad84bc19f5b9d65308`.
- Installed initramfs: 5,966,152 bytes, SHA-256
  `d18c11b84b8bd2e7542eb447d093337f8ec37eec8c342121de15866793f041fc`.
- No release signing key was available; verify the SHA-256 before use.

---

## [0.18.0] - 2026-11-16

### Security

- **Early boot now fails closed.** The shared initramfs rescue path halts by
default and opens a shell only when the kernel command line contains the exact
token `grintion.recovery=1`. A missing `recovery.sh`, a missing `runsvdir`, or
exhausted LUKS attempts power off instead of leaving an unauthenticated root
shell on the console. The installed recovery entry carries the opt-in flag and
is checked before its `rd.shell=0` halt branch.
- **Kernel lockdown is part of every boot path.** The kernel enables
`CONFIG_SECURITY_LOCKDOWN_LSM=y` with a forced integrity floor,
`CONFIG_LOCK_DOWN_KERNEL_FORCE_INTEGRITY=y`. Live, installed, recovery and UKI
command lines request `lockdown=confidentiality`, AppArmor and signed-module
enforcement.
- **Audit coverage now includes the privileged surface.** Rules watch PAM,
security policy, sysctl, firewall, USBGuard, SSH, package trust and the package
database, and record mount, ptrace, BPF, namespace and file-handle syscalls.
The audit service queries `auditctl -s` and refuses to report healthy unless
the kernel audit subsystem is enabled.
- **Kernel audit is armed before the daemon starts.** Every boot path passes
`audit=1`, and the rootfs generates `/etc/audit/audit.rules` from
`/etc/audit/rules.d` so the expanded policy is the file the service actually
loads. Without this the pre-daemon `auditctl -s` guard saw `enabled 0` and
refused to start the daemon.
- **Set-ID and SSH identity are no longer inherited.** The rootfs strips every
inherited setuid/setgid bit before applying the explicit allowlist, removes
baked SSH host keys, and the installer generates fresh host keys with
`ssh-keygen -A` and mode `0600` private keys.
- **Runtime hardening adds `vm.unprivileged_userfaultfd=0` and
`net.core.bpf_jit_harden=2`.**
- **System command names are no longer shadowed.** The advanced wrappers for
`mount`, `chroot`, `install`, `reset` and `ssh` are installed only under their
`grintion-*` names. Util-linux `mount`, coreutils `chroot`/`install`, ncurses
`reset` and OpenSSH `ssh` remain available to early boot, the installer and
package scripts. This fixed a live-boot failure where `mount -t proc` invoked
the Python wrapper and PID 1 executed the `chroot` wrapper instead of `chroot(1)`.

### Changed

- `grintion-security-report` now checks the effective boot command line, kernel
lockdown level, temporary-filesystem mount flags, audit rule coverage and SSH
host-key permissions in addition to the existing posture checks.
- Version metadata and current-facing documentation moved to 0.18.0.

### Tests

- `make check`: **256 passed**, 0 failures; shellcheck, Python compilation,
  documentation links, executable bits and staged-rootfs checks passed.
- Focused boot, system-tool and release-tool suites: **80 passed**.
- New regression coverage checks fail-closed recovery, the recovery/LUKS
  ordering, lockdown command lines, kernel lockdown symbols, expanded audit
  rules, generated audit policy, `audit=1` in every boot path, set-ID
  stripping, SSH host-key provisioning and the new report IDs.

### Release

- Rebuilt the x86_64 BIOS/UEFI ISO as 0.18.0:
  `output/grintion-os-x86_64.iso`, 148,422,656 bytes (142 MiB), SHA-256
  `bd05acd2ae72d628a904f2bc66dd94a99b0c172094eedb2978d4577d04897ff0`.
- `output/BUILD-INFO` records source commit `6b76a24`. The embedded live
  initramfs is 131,206,137 bytes with SHA-256
  `67b9bd5b78ceae9038675849a73901dbcb48b2acb29822b1fa1e657f644def23`,
  reports `Grintion-OS 0.18.0`, and carries the 42-line generated audit rule
  set. The installed initramfs is 5,966,152 bytes with SHA-256
  `d18c11b84b8bd2e7542eb447d093337f8ec37eec8c342121de15866793f041fc`.
- The kernel is `6.12.114-grintion`, 13,358,080 bytes, SHA-256
  `92565cb16bfa65bde804ebea36bf1f3b5451c70d5c2201e3f6ba5e4f7f858928`.
- Live boot was verified over the serial console with SeaBIOS and OVMF:
  root prompt, DHCP lease, nftables rules, AppArmor profiles, `auditd`,
  `grintion-doctor`, framebuffer console and `poweroff` all passed.

---

## [0.17.1] - 2026-11-15

### Fixed

- **Fresh images install packages with both `garb` and direct pacman.** The
  rootfs now ships the immutable `core.db`, `extra.db` and `multilib.db` from
  the pinned `2026/11/01` snapshot, so `sudo pacman -S firefox` no longer prints
  "database file for 'core' does not exist" followed by "target not found".
  `garb` still repairs a missing database on a custom root.
- **The mirror selector no longer chooses a host that cannot serve packages.**
  `umea.archive.pkgbuild.com` served `core.db` but returned 404 for package
  archives below `/repos`; it was selected as faster, producing a wall of
  download errors. Only the complete primary archive is built in; operators can
  add complete mirrors through `GRINTION_ALA_MIRRORS`.
- **Seeded package ownership no longer causes file conflicts or missing
  libraries.** Every package owning a path present in the image is recorded;
  partially present packages have their complete shared-library set copied in
  before the entry is written. Firefox no longer fails with `exists in
  filesystem`, and pacman no longer skips a package such as `libxcb` while
  `libxcb-render.so.0` is absent.
- **Unowned host desktop data is removed from the base.** GLib schemas, D-Bus
  service/policy files and udev rules/helpers from packages that are not
  installed are pruned, so the package that ships them can install cleanly.
- **`garb` maps command names to Arch packages.** `alsamixer` installs
  `alsa-utils` and `nvim` installs `neovim`; direct pacman still requires the
  Arch package name.

### Changed

- `make rootfs` downloads and caches the pinned pacman sync databases under
  `build/cache/pacman-sync/<snapshot>/` and installs them into
  `/var/lib/pacman/sync/`.
- The rootfs completes partially present shared-library sets from the build
  host before seeding pacman's local database, and the seed removes every
  unowned udev file while preserving the compiled `hwdb.bin`.

### Tests

- `make check`: **250 passed**, 0 failures; shellcheck, Python compilation,
  documentation links, executable bits and staged-rootfs checks passed.
- A fresh rootfs copy installed Firefox with direct
  `pacman -S --noconfirm firefox`: 166 packages, clean GTK hook, and
  `firefox --version` returned `Mozilla Firefox 159.0`.
- Direct pacman installed `btop`, `neovim`, `pipewire` and `alsa-utils` without
  `-Sy`; the previous `exists in filesystem` failures were gone.
- `garb install alsamixer guvcview` resolved `alsamixer` to `alsa-utils` and
  completed after retrying one reported udev conflict.
- The 0.17.1 rootfs build shipped `core.db`, `extra.db` and `multilib.db`,
  completed 440 shared-library files, seeded 165 packages, and removed 249
  unowned udev files.

### Release

- Rebuilt the x86_64 BIOS/UEFI ISO as 0.17.1:
  `output/grintion-os-x86_64.iso`, 148,103,168 bytes (141 MiB), SHA-256
  `188b30920f0818ee24f8df6cd9e34c6afbc653781ca97c462f4bacae99fa8677`.
- `output/BUILD-INFO` records source commit `da1f661`. The embedded live
  initramfs is 130,894,111 bytes with SHA-256
  `4ec917a460c026aab2b8e1a63fdaf31a1eb6fc0c54f3646ed2d588b2fee6f00a`,
  reports `Grintion-OS 0.17.1`, and carries the pinned sync databases
  (`core.db` 131,645 bytes, `extra.db` 8,955,316 bytes, `multilib.db` 85,174
  bytes). Limine offers live and recovery entries for 0.17.1.
- Live BIOS/UEFI boot, the installer and an installed reboot were not rerun for
  0.17.1.

---

## [0.17.0] - 2026-11-15

### Added

- **AppArmor user-space completeness.** `aa-status` reports loaded profiles,
  modes and per-process labels; `aa-unconfined` finds unconfined processes that
  own network sockets. Both are standard-library, read-only and fail closed
  when securityfs, `/proc` or a process label cannot be read.
- **Full GNU gzip command set.** `gzexe`, `zcmp`, `zdiff`, `zegrep`, `zfgrep`,
  `zforce`, `zgrep`, `zless`, `zmore` and `znew` are now part of the image
  contract alongside `gzip`, `gunzip` and `zcat`; `cmp` is required for `zcmp`.

### Fixed

- **The audit daemon and its log path now ship in release images.** The pinned
  rootfs container and CI host packages install `audit`, the rootfs creates
  `/var/log/audit` with mode 0750, and the service runs with umask 0077 from
  `/etc/sv/auditd/run`, so `/var/log/audit/audit.log` and service diagnostics in
  `/var/log/audit/auditd.log` are root-only. This fixes
  the missing `/var/log/audit/audit.log` on images built from hosts that did
  not have audit userspace installed.

### Security

- The rootfs build refuses GNU gzip older than 1.12, which fixes the `zgrep`
  arbitrary-file-write vulnerability (CVE-2022-1271).

### Tests

- `make check`: **245 passed**, 0 failures; shellcheck, Python compilation,
  documentation links, executable bits and staged-rootfs checks passed.
- `make iso`: passed with the staged Arch AppArmor parser
  (`GRINTION_APPARMOR_ROOT`); the build installed 244 required commands.

### Release

- Rebuilt the x86_64 BIOS/UEFI ISO as 0.17.0:
  `output/grintion-os-x86_64.iso`, 131,975,168 bytes (126 MiB), SHA-256
  `13b344520e2d4ccf796905216ef37b4582f16017460d6c6879cd5e47007ef048`.
- `output/BUILD-INFO` records source commit `e7ccbd3`. The live initramfs
  reports `Grintion-OS 0.17.0`; the image contains the full gzip companion set,
  `aa-status`, `aa-unconfined`, all four audit binaries, and `/var/log/audit`
  with mode 0750.
- Live BIOS/UEFI boot, the installer and an installed reboot were not rerun for
  0.17.0.

---

## [0.16.1] - 2026-11-14

### Fixed

- **VM mouse desynchronisation resolved for all compositor paths.**
  Three distinct bugs caused the guest cursor to drift away from the host
  pointer in QEMU/libvirt/VirtualBox VMs:

  1. **Bitmask parser false-positive** (`bin/pointer-sync`): `/proc/bus/input/devices`
     bitmask lines can span multiple space-separated 32-bit hex words (e.g.
     `B: ABS=0 0 0`). The old `re.search` negative look-ahead only anchored to
     end-of-string, so `B: ABS=0 0 0` was incorrectly matched by the leading
     `=0` before the spaces — making `pointer-sync` believe an absolute tablet
     was present and suppressing the relative mouse. Replaced with
     `_has_nonzero_bits()` that splits on whitespace and tests each word.

  2. **Touchpad mis-classified as VM tablet** (`bin/pointer-sync`): internal
     touchpads also expose `ABS` axes. A system with a touchpad + PS/2 mouse
     (but no USB tablet) would incorrectly suppress the PS/2 mouse. Added
     `_is_vm_absolute_tablet()` which rejects devices with `ABS_MT_*` bits
     (Linux input bit 47+, i.e. touch surfaces).

  3. **Wayland compositor coverage gap** (`etc/sv/greetd/run`): the
     `display-manager` service (Xorg/KWin) already ran `grintion-pointer-sync`
     before starting, but `greetd` — used by **Sway** and **KDE Plasma
     Wayland** — did not. Wayland compositors were therefore still receiving
     both pointer streams and exhibiting the classic two-cursor drift. The same
     guard block is now added to `etc/sv/greetd/run`.

### Tests

- `test_multiword_zero_abs_line_is_not_treated_as_absolute_pointer` — regression
  test for the multi-word all-zero ABS bitmask false-positive.
- `test_touchpad_abs_axes_do_not_suppress_relative_mouse` — verifies that a
  Synaptics touchpad with MT axes does not suppress the USB/PS2 mouse.
- `test_greetd_service_runs_pointer_sync_before_compositor` — asserts the greetd
  service calls `grintion-pointer-sync` before `exec /usr/bin/greetd`.
- Full suite: **248 passed**, 0 failures.

---

## [0.16.0] - 2026-11-14

### Added

- **AppArmor 2.0** (`bin/apparmor`) — complete rewrite with AST-level
  brace-depth tracking, quote-aware comment stripping, and multi-line header
  support so that all profiles in multi-profile files (cups, snapd, apparmor
  itself) are enumerated correctly.
  - Fail-closed atomic rollback: syntax is validated with the system parser
    before any file is written; a reload failure reverts the on-disk copy so
    disk and kernel state never silently diverge.
  - securityfs cross-checking: every status/verify command reads
    `/sys/kernel/security/apparmor/profiles` and cross-checks it against the
    on-disk tree; files present on disk but absent from the kernel are flagged
    as `missing`.
  - Full flag preservation: `complain` ↔ `enforce` mode changes only add or
    remove the `complain` token; `attach_disconnected`, `mediate_deleted`,
    `chroot_relative`, `audit`, and all other flags are kept verbatim.
  - Multi-profile file awareness: `load-all`, `set`, `complain`, and `enforce`
    sub-commands iterate every `ProfileBlock` in each file, not just the first
    declaration.
  - `--json` output for `status`, `verify`, `list`, and `show`.
  - `--dry-run` for all write operations (`set`, `load-all`, `complain`,
    `enforce`).
  - Drops privilege requirement in test/CI environments where
    `GRINTION_APPARMOR_DIR` or `GRINTION_APPARMOR_PARSER` is set.

- **Clean command names** — the redundant `grintion-` prefix is stripped from
  all 75 utilities in `bin/`. Commands are now invoked as `install`, `config`,
  `desktop`, `apparmor`, `firewall`, `audit`, etc.
  - `build/make-rootfs.sh` automatically creates
    `/usr/bin/grintion-<name> → /usr/bin/<name>` symlinks in the rootfs at
    build time, so every existing script and documentation reference continues
    to work without modification.
  - `bin/doctor`, `bin/help`, `bin/tour`, and `bin/welcome` detect their own
    invocation name at runtime and use it in help text.

### Changed

- Version bumped to `0.16.0` across `VERSION`, `etc/grintion/version`,
  `etc/issue`, `etc/motd`, `etc/motd.in`, `etc/motd.installed.in`, the SPDX
  SBOM generator in `bin/audit`, the UKI fallback identity in `bin/uki`,
  `bin/welcome`, and all documentation.
- `README.md` repository layout section updated to reflect clean command names
  with a note that legacy symlinks are generated automatically.
- `docs/INSTALL.md`, `docs/BUILDING.md`, `docs/RECOVERY.md`,
  `docs/VERIFICATION.md`, `docs/PACKAGE-MANAGER.md`, and `docs/ROADMAP.md`
  updated to reference 0.16.0.
- `SECURITY.md` current release and supported-version table updated to 0.16.0.

### Fixed

- `import sys` added to `bin/hwinfo`, `bin/bench`, and `bin/load` (Python
  `NameError` on `--json` path).
- `from pathlib import Path` added to `bin/tour`.
- `bin/doctor` POSIX-sh compatibility: removed `local` keyword from two
  variable declarations that caused `dash` to abort.

### Tests

- `tests/test_phase8_security_hardening.py` — 20 AppArmor 2.0 tests: profile
  block parsing, mode transitions, securityfs cross-check, JSON output, dry-run
  safety, and rollback simulation. All pass in a non-root CI environment.
- Full `make check` suite: 245 tests, 0 failures, shellcheck 0 warnings.

---

## [0.15.0] - 2026-11-14

### Added

- **Sixteen advanced administration commands**, all shell/Python from the base
  image with no new dependencies, documented in
  [docs/COMMANDS.md](docs/COMMANDS.md):
  - Storage: `grintion-disk` (inventory, SMART health, fstrim, fstab validation),
    `grintion-mount` (fstab-backed mounts with rollback), `grintion-swap`
    (swap files, partitions, zram and swappiness), `grintion-space`
    (disk and inode usage).
  - Services: `grintion-service` (runit list/status/enable/logs/health) and
    `grintion-timer` (cron expressions, intervals, daily/weekly/monthly/boot
    schedules, each as a supervised runit service).
  - Network: `grintion-netdiag` (interfaces, routes, latency, DNS, path MTU,
    TCP checks, sockets) and `grintion-dns` (managed resolvers with timing and
    structural checks).
  - Security: `grintion-firewall` (additive deny overlay loaded after the
    profile ruleset by the `firewall` service), `grintion-ssh` (keys, agent,
    client audit) and `grintion-cert` (inspect, verify, generate and expiry).
  - Operations: `grintion-logs` (search, severity scan, copytruncate rotation),
    `grintion-load` (CPU/memory/PSI and top), `grintion-bench` (CPU, memory,
    disk and baseline comparison), `grintion-modules` (module inventory,
    parameters, blacklist, taint) and `grintion-time` (clock, RTC, NTP peers,
    timezone).
- The `firewall` runit service applies the blocklist overlay after the security
  profile succeeds; overlay failures are logged and never replace the profile.
- `grintion-welcome`, `grintion-help` and `grintion-tour` discovery paths now
  mention the new tooling.

### Changed

- Version bumped to 0.15.0 across `VERSION`, `/etc/grintion/version`,
  `/etc/issue`, `/etc/motd`, the SPDX SBOM generator, the UKI fallback
  identity and the release documentation.

### Tests

- `tests/test_advanced_commands.py` covers help output, every tool's JSON
  surface, sandboxed mutations, fstab rollback, timer scheduling and execution,
  SSH audit findings, certificate generation/verification, firewall rendering,
  log rotation planning, benchmarks and threshold exits. It runs as part of
  `make check`.

---

## [0.14.3] - 2026-11-14

### Fixed

- **Package downloads use the fastest official Arch Linux Archive endpoint.**
  The primary archive was slow enough to make a KDE transaction painful.
  `grintion-pacman-mirror` now probes the official ALA hosts, rewrites the three
  dated `Server` lines to the faster reachable endpoint, and keeps the primary
  as a fallback. `garb`, desktop installs, the installer, application profiles,
  HWE/DKMS kernel installs and driver selection all run it first. Parallel
  downloads increased from 5 to 10.
- **Boot diagnostics no longer overwrite the login prompt.** `seatd`, the
  firewall service and zram now write to `/var/log/seatd.log`,
  `/var/log/firewall.log` and `/var/log/zram.log` instead of tty1.
- **The OS identity no longer renders `(MISS)` as if a value were missing.**
  `os-release` and the Limine interface branding use `Grintion-OS 0.14.3`; the
  MISS philosophy remains in the boot banner and README.
- **The live banner reports the actual console device.** fastfetch's terminal
  detection showed the outer runtime name (`runsc`) instead of the tty. The
  configuration now prints `tty` (for example `/dev/tty1`).
- **GNOME is no longer offered where it cannot work.** The installer menu and
  help no longer list it, the installer rejects `--desktop gnome` before
  partitioning with the systemd requirement, and the welcome guide no longer
  suggests it.

### Release

- Rebuilt the x86_64 BIOS/UEFI ISO as 0.14.3:
  `output/grintion-os-x86_64.iso`, 132,169,728 bytes (126 MiB), SHA-256
  `3dcf4ad1ac86b39f9ba1960deb864883cb5864bdd767b69bf21d951b857eb6bf`.
- `make check` passes with 203 tests, and `make iso` completed from commit
  `3ed5b11`. Live BIOS/UEFI boot, the installer and an installed reboot were
  not rerun for 0.14.3.

### Release

- Rebuilt the x86_64 BIOS/UEFI ISO as 0.15.0:
  `output/grintion-os-x86_64.iso`, 132,220,928 bytes (126 MiB), SHA-256
  `96f14a1d45fbe328bd4c92e08be217965e0d5bbcf23da45c6158c645c065fde6`.
- `make check` passes with 236 tests. The ISO was rebuilt from commit
  `9f4eb10` with a staged AppArmor package because the host has no system
  `apparmor_parser`. Live BIOS/UEFI boot, the installer and an installed reboot
  were not rerun for 0.15.0.

---

## [0.14.2] - 2026-11-14

### Fixed

- **An installed console boots quietly.** `auditd` now writes service output to
  `/var/log/audit/auditd.log` instead of the console, and keeps running when a
  rule is rejected instead of returning every audit record to the kernel
  console. The live and installed initramfs, runit stage 1, Limine entries and
  snapshot entries set `loglevel=3`, so early udev PATH records, AppArmor
  `STATUS` records and failed logins no longer scroll over the login prompt.
  The installed banner names the account to log in with.
- **`garb install` works on a fresh install without a manual database sync.**
  The image ships the seeded local pacman database but no `core.db`/`extra.db`,
  so pacman reported "database file for 'core' does not exist" and "target not
  found" for every package. `garb` now downloads missing sync databases before
  the first install, search, info or upgrade, and prints an actionable message
  when the network is unavailable.
- **Common package names resolve.** `kde-plasma` maps to `plasma-meta`,
  `NetworkManager` is normalized to `networkmanager`, and an unknown target
  points at `garb search` and `grintion-desktop install`.
- **Arch-guide commands fail with guidance.** A tracked `pacstrap` shim
  explains that Grintion installs from the live image, and the installed MOTD
  lists `sudo garb install <package>`, `sudo garb update` and
  `sudo grintion-desktop list` instead of leaving users to copy pacman flags.
- **The installer summary lists the first post-reboot commands**, including the
  login account and how to add a desktop after `--desktop none`.

### Release

- Rebuilt the x86_64 BIOS/UEFI ISO as 0.14.2:
  `output/grintion-os-x86_64.iso`, 132,149,248 bytes (126 MiB), SHA-256
  `0010c63726d168c511cacd05772e84f3a26cdbc2589b905468eb111f3a0aca27`.
- `make check` passes with 197 tests. The build used a staged AppArmor package
  because the host has no system `apparmor_parser`. Live BIOS/UEFI boot and an
  installed reboot were not rerun for 0.14.2.

---

## [0.14.1] - 2026-11-13

### Fixed

- **Desktop installs now provide NetworkManager, not just the package.** KDE's
  `plasma-meta` pulled in `networkmanager`, but the image only had the
  dhcpcd-based `network` runit service, so Plasma, XFCE and LXQt applets
  reported "NetworkManager service not running". Every supported graphical
  profile now installs the matching applet and enables the tracked
  `/etc/sv/NetworkManager` service, replacing `/var/service/network` to avoid
  two DHCP managers on one interface. `sudo grintion-desktop network` repairs
  an existing desktop installation. The repair command waits for `runsvdir` to
  publish the service instead of reporting a false failure after a fixed
  three-second delay.

### Release

- Rebuilt the x86_64 BIOS/UEFI ISO as 0.14.1:
  `output/grintion-os-x86_64.iso`, 132,165,632 bytes (126 MiB), SHA-256
  `199728dc07aeb3aa49f6956e9b2351d7c9c7a37ecad133dbb0239c6c0c4256c6`.
- `make check` passes with 191 tests. The final image passed QEMU SeaBIOS and
  OVMF UEFI live boot. A live probe installed NetworkManager, enabled the runit
  service, obtained DHCP address `10.0.2.15/24`, resolved DNS, passed ICMP and
  fetched `http://example.com`.

---

## [0.14.0] - 2026-11-13

### Added

- **32-bit compatibility policy.** `grintion-arch` reports CPU, kernel and
  userland bitness, IA32 emulation and the 32-bit loader. The installer refuses
  a 64-bit image on a 32-bit-only CPU instead of writing an unbootable disk, and
  `--compat32` installs `lib32-glibc`/`lib32-gcc-libs` on capable systems.
- **Automatic hardware selection.** `grintion-driver-select` resolves PCI/USB
  modalias values, finds the driver module and its firmware with `modinfo`,
  reports missing firmware per device, and installs only the matching firmware
  and CPU microcode packages. `grintion-install` applies it by default and adds
  the microcode early-load image to Limine.
- **Firmware-aware hardware reports.** `grintion-hwreport` (and
  `grintion-hwinfo`) state explicitly when a Wi-Fi card needs
  `linux-firmware-*` and will not work on the base image.
- **Self-healing beyond boot-health.** `grintion-selfheal` repairs tmp modes, a
  read-only root, broken service links, stale locks, resolver state, loopback,
  unloaded AppArmor policy, inactive zram and exited services.
- **Real auditd.** The image now ships `auditd`, `auditctl`, `ausearch` and
  `aureport` with their library closure, focused rules, and an enabled service.
- **Snapshot retention and safer rollback.** `grintion-snapshot rollback`
  supports `--dry-run`/`--yes`, keeps a pre-rollback safety snapshot and retains
  only the three newest `@broken-*` roots; `prune` and `status` were added.

### Changed

- **Live and installed images use zstd initramfs.** The 141 MiB gzip live
  initramfs is replaced by zstd (kernel `CONFIG_RD_ZSTD`); the measured image
  drops from 141 MiB to 111 MiB and compression takes 50 s instead of 112 s.
  The installer copies with `rsync --whole-file`
  because the source is local RAM, and the live overlay is capped at 50% of RAM.
- **RAM efficiency.** zram is enabled with zstd, sysctl uses swappiness 100 and
  `page-cluster=0`, and Btrfs installs use `compress=zstd:1`.
- **AppArmor** gained profiles for dhcpcd, wpa_supplicant and bluetoothd, and the
  boot service now verifies kernel enforcement instead of trusting parser exit
  codes.
- **grintion-doctor** now checks architecture, kernel features, AppArmor kernel
  state, auditd consistency, firmware presence, services, zram, disk/inode
  pressure, snapshots, boot health, time, DNS and entropy, with `--json` and
  `--strict`.

### Release

- Rebuilt the 0.14.0 release image: 132,139,008 bytes (126 MiB), SHA-256
  `e8ec502424a52636848e731c0b5b899bbbf2a1e69f88b5dd11de078cb4bc0428`.
- The final ISO boots under QEMU SeaBIOS and OVMF UEFI to the 0.14.0 live root
  shell with kernel `6.12.114-grintion`; DHCP, nftables, AppArmor, sudo, the
  framebuffer console and the runtime `grintion-doctor` check pass.

---

## [0.13.1] - 2026-11-12

### Security

- **Security profiles are fail-closed instead of config-only.** `grintion-security
  set` now applies the USB policy, loads AppArmor and verifies enforcement, then
  validates and applies a generated nftables ruleset before writing profile
  state. A failed control rolls back the profile configuration and firewall;
  `--config-only` is the explicit image-build path. `verify` inspects the active
  nftables chain, AppArmor JSON, USB state and auditd availability. The base
  image does not ship auditd userspace, so it is reported as a warning rather
  than a passing control.
- **Package archives and repository metadata are bounded.** `garb` rejects
  duplicate archive paths, more than 200,000 members, metadata over 4 MiB,
  expanded payloads over 8 GiB, unsafe symlinks and setuid/setgid payloads.
  Downloads stream to a temporary file, are checked against the declared size
  and SHA-256, and are atomically renamed. Indexes and signatures have 64 MiB /
  16 KiB caps; index expiries are limited to 90 days; unreadable cached indexes
  fail closed. Installation preflights free space.
- **Integrity checks detect privilege changes, not only content changes.**
  `grintion-integrity` baselines mode, owner, group and size alongside SHA-256,
  reports newly added setuid/setgid bits, canonicalizes monitored roots, uses
  `lstat`, and writes the baseline atomically with mode 0600.
- **Boot-health state is atomic and locked.** Invalid counters are bounded
  instead of parsed as shell arithmetic; attempts are replaced atomically under
  a lock; auto-revert edits Limine through a validated temporary file with a
  backup. It still only changes the default boot entry and does not restore a
  filesystem.
- **Firewall boot fallback.** The firewall service prefers the active profile
  ruleset and falls back to `/etc/nftables.conf` when generation or application
  fails, so a bad profile update cannot silently leave no rules loaded. Added
  `kernel.kexec_load_disabled=1` and `vm.mmap_min_addr=65536`, and stage 1 now
  logs sysctl failures to `/var/log/sysctl.log`.

### Verification

- `make check`: **181 passed**, including new coverage for archive/index limits,
  setuid rejection, transactional profile apply and rollback, mode-aware
  integrity detection, and boot-health auto-revert.
- The final ISO boots under QEMU SeaBIOS and OVMF UEFI. Both runs reached the
  live root shell as Grintion-OS 0.13.1 with kernel `6.12.114-grintion`, DHCP,
  nftables, AppArmor enforce mode, sudo, the framebuffer console and
  `grintion-doctor` exit 0.
- These were firmware/VM boot tests, not a bare-metal hardware test. The
  installer and installed-system reboot paths were not rerun for this patch.

### Release

- ISO: `grintion-os-x86_64.iso`, 164,843,520 bytes (158 MiB)
- SHA-256: `0fcc5c57947fc77198fa0b0c2f91f7a3e77bae41676b0539d876f186c3d62edb`
- `BUILD-INFO` records source commit `4900b8d`; the tag includes the follow-up
  verification documentation.
- No release signing key was available, so the artifact is unsigned. Verify the
  SHA-256 before use.

---

## [0.13.0] - 2026-11-12

### Added

- **Optional LTS, HWE and DKMS kernel selection.** The installer accepts
  `--kernel lts|hwe|dkms` and the guided wizard asks for a flavor. LTS is the
  source-built 6.12 kernel. HWE and DKMS install Arch's current kernel, matching
  headers and (for DKMS) module-build support from the pinned snapshot, build a
  Grintion-specific initramfs, and add a separate Limine entry. The LTS entry is
  retained as a fallback. HWE/DKMS have not been boot-verified in this tree.
- **VM pointer synchronization.** XFCE, KDE, LXQt and i3 profiles now install
  `xf86-input-libinput`, and the display-manager service runs
  `grintion-pointer-sync` before Xorg/KWin. When QEMU/libvirt/VirtualBox exposes
  both an absolute tablet and a relative PS/2 mouse, the relative duplicate is
  marked `LIBINPUT_IGNORE_DEVICE=1`; without a tablet it remains enabled.

### Fixed

- **Firefox and other package installs no longer collide with seeded X
  libraries.** `build/seed-pacman-db.py` now records library-only packages whose
  complete `.so` set is present, including `libxss`; a later `firefox`
  transaction no longer fails with `exists in filesystem`.
- **Pacman mount-table and privilege failures are handled explicitly.** The
  pacman backend repairs `/etc/mtab` to `/proc/self/mounts` before mutating
  transactions and refuses a non-root `/` install with an actionable message
  instead of pacman's misleading `/etc/mtab: Permission denied`.
- **Xorg no longer loads explicit evdev fallbacks beside libinput.** The
  fallback is only generated when udev's control socket or the libinput driver
  is unavailable, avoiding two competing pointer devices in a VM.

### Verification

- `make check`: **176 passed**.
- The final ISO boots under BIOS and UEFI; both runs report Grintion-OS 0.13.0,
  kernel `6.12.114-grintion`, DHCP, nftables and AppArmor enforce mode.
- BIOS and UEFI installer runs both complete, reboot from the installed disk,
  log in as the created user, and verify the installed marker, udev/seatd,
  DHCP and sudo.
- The final staged pacman database records `libxss 1.2.5-1` as the owner of
  `/usr/lib/libXss.so`, removing the file conflict that blocked Firefox.
- `grintion-pointer-sync` and the `xf86-input-libinput` profile package are
  present in the image; unit tests cover tablet detection and the Xorg evdev
  fallback guard.
- HWE and DKMS installs are covered by a mocked installer test only. They were
  not booted, and no rendered XFCE/KDE pointer test was run.

### Release

- The 0.13.0 ISO is **164,831,232 bytes (158 MB)** with SHA-256
  `83a2faa6015a61b7ea107460bfdc9f6a45406f92fb1ad0d7d43fc73b60c32511`.
  It was built from release commit `63e48d3`; `output/BUILD-INFO` records that
  commit. No release key was available, so the artifacts are unsigned; verify
  the checksum before use.

---

## [0.12.1] - 2026-11-12

### Fixed

- **Desktop packages resolve against the image, not rolling OpenSSL 4.** The
  live arch mirrors moved to `openssl 4.1.0-1` (`libcrypto.so=4-64`), while the
  image's `cryptsetup`, `curl`, `pacman` and `sudo` require
  `libcrypto.so=3-64`. KDE and every other desktop failed before installing
  with `breaks dependency 'libcrypto.so=3-64'`. `/etc/pacman.conf` now uses the
  dated Arch Linux Archive snapshot from `config/arch-snapshot`
  (`2026/11/01`), whose OpenSSL 3.6.5 satisfies the seeded base.
- **Udev no longer prints unresolved groups beside the login prompt.** The
  base account manifest now declares `colord` and `spice-webdavd`, which the
  copied host rules reference. `make-rootfs.sh` now fails the image build if
  any staged udev rule names a group that `/etc/group` does not contain.
- **Udev and NTP diagnostics stay off the console.** `systemd-udevd` writes to
  `/var/log/udev.log`; the timesync service waits until a configured NTP peer
  actually resolves, writes to `/var/log/timesync.log`, and backs off instead
  of restarting `ntpd` in a loop while DHCP is still running.
- **A failed desktop pre-install is no longer announced as a successful
  installation.** The summary says `[!] installation incomplete` when the
  desktop or structural self-test failed, while preserving the usable base
  system and the existing nonzero exit status.
- **Large desktop downloads no longer abort on archive low-speed timeouts.**
  The dated archive can be slower than pacman's default cutoff; the 1.2 GiB
  KDE transaction failed with `Operation too slow` after partially downloading.
  `/etc/pacman.conf` disables that timeout and `grintion-desktop` passes
  `--disable-download-timeout`, so a slow but progressing download can finish.
- **KDE no longer fills the live RAM overlay before failing.** A non-persistent
  live boot has roughly half of RAM for its writable overlay, while KDE needs
  about 4.8 GiB for the download and installed files. The desktop installer now
  stops first and points to `grintion-install --desktop kde`, which uses the
  target disk; machines with a large enough persistent overlay still install
  normally.

### Verification

- `make check`: **171 passed**.
- The rebuilt ISO boots under BIOS and UEFI with no `Unknown group`,
  `Failed to resolve group`, `ntpd: bad address`, or default interface-naming
  line on the console.
- The installer test installs to a QEMU disk, reboots, logs in as the created
  user, and verifies udev/seatd, DHCP, sudo, the clean login console and the
  installed marker.
- A 4 GiB live VM verifies that a direct KDE install stops before downloading
  into the 1.9 GiB RAM overlay and points to `grintion-install --desktop kde`.
- Pacman repository metadata was checked directly: the `2026/11/01` snapshot
  contains `openssl 3.6.5-1`, which provides `libcrypto.so=3-64` and
  `libssl.so=3-64`; the rolling database contains `openssl 4.1.0-1`, which
  provides only the `=4-64` symbols. `pacman -Sp plasma-meta konsole dolphin
  sddm xorg-server` resolves without a dependency conflict.
- A full KDE target-disk installation completed with `[+] Grintion-OS 0.12.1
  installed` and `desktop: kde (ready on boot)`. The installed disk contains
  `sddm`, `plasmashell`, `plasma-meta 6.8-1`, `openssl 3.6.5-1`, a running
  `seatd`, the display-manager link and the SDDM Wayland wrapper; udev and
  timesync logs are clean. A graphical KDE session was not rendered in this
  run; the 0.11.0 render remains the visual evidence.

### Release

- The 0.12.1 ISO is **164,825,088 bytes (158 MiB)** with SHA-256
  `6123671524e5499678ee8d02469705259344e9522f7ee6316379a43452971163`.
  It was built from this tree before the release commit; `output/BUILD-INFO`
  records `git_commit=cc3480a`. No release key was available, so the artifacts
  are unsigned; verify the checksum before use.

---

## [0.12.0] - 2026-11-11

### Security

- **AppArmor is now enforced instead of merely shipped.** The kernel contract
  enables `CONFIG_SECURITY_APPARMOR` and the boot command line selects
  `security=apparmor apparmor=1`; `/etc/runit/1` mounts securityfs and the new
  `apparmor` runit service loads every profile at boot. Previously the profiles
  in `/etc/apparmor.d/` were never parsed, so they confined nothing.
- **Profiles deny credentials, host keys, kernel memory, raw block devices and
  dangerous capabilities.** `grintion-apparmor` gained `load-all` and `verify`,
  and `status` now separates profiles on disk from profiles the kernel has
  actually loaded. `grintion-security-report` reports loaded/complain-mode
  profiles and an exposed X11 TCP listener.
- **X11 no longer exposes TCP or abstract-socket transports.** `xserverrc`,
  LightDM's `xserver-command` and SDDM's `[X11] ServerArguments` pass
  `-nolisten tcp -nolisten local`; a session hook keeps `xhost` access control
  enabled and `$XAUTHORITY` at mode 0600. `Xwrapper.config` remains
  console-user-only.

### Verification

- `make check`: **165 passed**.
- Kernel `6.12.114-grintion` built with `CONFIG_SECURITY_APPARMOR=y` and
  `CONFIG_SECURITYFS=y`; every boot path passes `security=apparmor apparmor=1`.
- The shipped `apparmor_parser` 4.1.8 parses all three profiles; `make rootfs`
  now fails closed when a profile does not parse.
- QEMU/KVM live boot passed on BIOS and UEFI. In both runs AppArmor reported
  `enabled=Y`, the `apparmor` service was running, and `/usr/bin/garb`,
  `/usr/bin/grintion-network` and `/usr/bin/browser-sandbox` were loaded in
  enforce mode. `grintion-doctor` exited 0.
- X11 configuration was validated statically; graphical sessions were not
  re-rendered for this release.

### Release

- The 0.12.0 ISO is **164,823,040 bytes (157 MiB)** with SHA-256
  `9c5ec96646002f1f2e550524d26b1951901d6841ee54eba66ddee796b63005c9`.
  It was built from this tree before the release commit; `output/BUILD-INFO`
  records `git_commit=3fe543c`. No release key was available, so the artifacts
  are unsigned; verify the checksum before use.

---

## [0.11.0] - 2026-11-11

### Fixed

- **KDE Plasma renders on Wayland without systemd or logind.** SDDM's
  packaged Wayland session expects `pam_systemd` to create
  `XDG_RUNTIME_DIR`; without it KWin exited with "Could not create wayland
  socket" and the screen stayed black. A tracked
  `/etc/sddm/wayland-session-grintion` wrapper creates a private per-user
  runtime directory, exports `XDG_SESSION_TYPE=wayland` and `SEATD_SOCK`,
  and `grintion-desktop` points `[Wayland] SessionCommand` at it. Human
  accounts are also added to `video`, `audio`, `input`, `render` and (for
  Wayland profiles) `seat`; without those groups nothing can open
  `/dev/dri/card0`, `/dev/snd/*` or `/dev/input/*`. Duplicate group lines
  (`render`, `input`) that made `usermod` refuse are collapsed first.
  Verified in QEMU/KVM on an installed image: `kwin_wayland`,
  `plasmashell` and `ksmserver` run and the framebuffer shows 1,023,917
  non-black pixels.
- **LXQt actually starts.** The `lxqt` package set ships no
  `/usr/share/xsessions/lxqt.desktop`, so LightDM had no session to launch
  and autologin returned to the greeter. A tracked session entry is
  installed when the package does not provide one. Verified with LightDM in
  QEMU/KVM: `lxqt-session`, `openbox`, `lxqt-panel` and `pcmanfm-qt` run and
  the framebuffer shows 1,022,249 non-black pixels. LXQt stays on LightDM;
  SDDM's X11 path still cannot manage the VT without logind.
- **Desktop installs survive seeded file conflicts.** The seed database can
  leave unowned files (`libnl`, `libbsd`, `gtk4`, ...) that make the first
  pacman transaction fail. The installer retried only once and stopped
  without re-reading the second failure, so e.g. a Sway install aborted.
  It now retries up to three times and merges the conflict paths reported by
  each failed attempt, still refusing security-sensitive paths.
- **GNOME is no longer installed as a broken desktop.** GNOME 51's
  `gnome-session` starts `gnome-session@gnome.target` through
  `org.freedesktop.systemd1` and aborts with "Failed to start unit" when it
  is absent. GDM also produced no greeter without logind. The profile is
  marked `REQUIRES_SYSTEMD=1` and `grintion-desktop install gnome` now fails
  before downloading packages, with an explanation and the supported
  alternatives. This is an upstream hard dependency, not a configuration
  bug.
- **Sway renders.** Arch's `seatd` package replaces `libseat` and ships
  `libseat.so.1`, but the base image only carried the seeded `seatd` binary,
  so pacman treated the package as installed and the library never appeared;
  `sway` died with `libseat.so.1: cannot open shared object file`. The Sway
  profile now lists `seatd` (forcing the full reinstall), the installer fails
  if `libseat.so` is still absent, and the profile adds `swaybg`. Each human
  account gets `~/.config/sway/config` copied from the package template with
  `/etc/sway/config.d/50-grintion-session.conf`, which starts the shared
  audio stack and sets a solid background so the session is never an
  ambiguous black frame. Verified in QEMU/KVM: `sway`, `swaybg` and
  `swaybar` run and the framebuffer shows 1,023,950 non-black pixels.
- **Desktop tools are installed once.** `make-rootfs.sh` copied every
  Grintion tool into both `/usr/bin` and `/usr/sbin`. Root's `PATH` searches
  `/usr/sbin` first, so an updated `/usr/bin/grintion-desktop` was shadowed
  by the stale `/usr/sbin` copy and installer fixes appeared not to run (the
  missing Sway per-user config was the visible symptom). Only `/usr/bin` is
  populated now.
- **Audio starts in Wayland sessions and finds the real sound card.**
  `grintion-session` started PipeWire/WirePlumber before `dbus-run-session`, so
  WirePlumber had no session bus. The shared `bin/grintion-audio` helper now
  runs inside the session bus, is invoked by both the X11 hook and an XDG
  autostart entry, and unmutes every ALSA card instead of only card 0. The
  hard-coded `plughw:0,0` PipeWire sink was removed; WirePlumber enumerates
  the actual card through udev. Desktop profiles now install
  `linux-firmware` and `wireless-regdb`. The rebuilt ISO passes BIOS/UEFI
  live boot and the XFCE QEMU probe: install, dynamic sink, `pw-play`, a
  suspended-sink `aplay` diagnostic and WAV capture.
- **LXQt uses LightDM.** LXQt is an X11 desktop and SDDM was never rendered in
  this runit image; its profile now uses the verified LightDM/X11 path.
- **Common Wi-Fi drivers are built.** The kernel configuration now enables
  Intel, Realtek, MediaTek, Qualcomm Atheros and Broadcom wireless drivers,
  with the matching firmware package available to desktop installs.
- **Invalid desktop selections fail before partitioning.** `grintion-install`
  validates the profile before any disk operation, instead of writing a base
  system and failing at the end.

### Changed

- The version is now **0.11.0** in `VERSION`, `/etc/grintion/version`,
  `/etc/issue`, `/etc/motd`, `grintion-audit`, `grintion-uki`,
  `grintion-welcome` and the current-facing documentation.
- Desktop profiles list `seatd` explicitly (KDE and Sway), and Sway adds
  `swaybg` for the default background.

### Verification

- `make check`: **162 passed**, including the new seat-library, Sway config
  and single-install-location tests.
- KDE Plasma (SDDM/Wayland) rendered in QEMU/KVM: 1,023,917 non-black pixels,
  `kwin_wayland`, `plasmashell` and `ksmserver` running.
- LXQt (LightDM/X11) rendered: 1,022,249 non-black pixels, `lxqt-session`,
  `openbox`, `lxqt-panel` and `pcmanfm-qt` running.
- Sway rendered: 1,023,950 non-black pixels, `sway`, `swaybg` and `swaybar`
  running, `~/.config/sway/config` includes `/etc/sway/config.d/*`, and
  `libseat.so.1` is present. The QEMU probe has no sound device; the
  PipeWire/WirePlumber stack started with a `pipewire-0` socket, but playback
  was not exercised in the Sway session.
- The KDE and LXQt screenshots come from installed images. Sway was also
  verified from a fresh 0.11.0 ISO install: `grintion-install --desktop sway`
  completed, the installed disk booted, `/usr/bin/grintion-desktop` existed
  without a shadowing `/usr/sbin` copy, the user config was created, and
  Sway rendered the same 1,023,950 non-black pixels with PipeWire running.

### Known limitations

- GNOME is refused. `gnome-session` 51 starts its units through
  `org.freedesktop.systemd1`; supporting it needs a patched session manager
  or a systemd-user shim, neither of which is shipped.
- Desktop audio playback remains verified end-to-end on XFCE only. KDE, LXQt
  and Sway start the shared stack, but no QEMU audio capture was run there.
- Bare-metal GPU, input, Wi-Fi and audio testing remains out of scope for
  this release.

### Release

- The 0.11.0 ISO is **163,862,528 bytes (156 MiB)** with SHA-256
  `fcdbc0d9a1ac7f47540ecbffa36277fc20916a865e90048acc7ba08ee4335194`.
  It was built from this tree; `output/BUILD-INFO` records
  `git_commit=a27cb7b`. `build/test-boot.sh` passed on BIOS and UEFI.

## [0.10.1] - 2026-11-08

Bug-fix release for package delegation, the pacman database seed, TLS trust,
clock synchronization, and UTF-8/locale output.

### Fixed

- **`garb install` no longer reinstalls packages that are already current.**
  The pacman translation used `-S`, which prints `warning: <pkg> is up to date
  -- reinstalling` and rewrites the installed package. `install` now passes
  `--needed`, so it means "ensure present", and reports when every requested
  package was already installed. `garb upgrade` and `garb install --upgrade`
  remain the explicit reinstall/upgrade paths.
- **The seeded pacman database records only files that exist in the image**
  (`build/seed-pacman-db.py`). The build used to copy the build host's entire
  file inventory and `mtree` for every seeded package. pacman therefore saw
  thousands of owned paths the rootfs never contained (for example
  `util-linux`: 1688 recorded paths, 44 present), and reinstalling a seeded
  package emitted hundreds of `warning: could not get file information for
  usr/share/man/...` lines while removing the old version. Seeded entries now
  carry a pruned inventory and an `mtree` regenerated from the assembled
  rootfs, so those warnings disappear and `pacman -Qkk` verifies the image
  instead of a build-host tree.
- **OpenSSL's default trust store is complete.** The image shipped only
  `/etc/ssl/certs/ca-certificates.crt`; `/etc/ssl/cert.pem` — the CAfile that
  OpenSSL's compiled-in defaults use — was missing. Anything relying on
  `SSL_CTX_set_default_verify_paths()` (Python's `ssl` module, `openssl
  s_client`, libraries that do not set their own bundle) trusted zero CAs.
  `build/make-rootfs.sh` now creates the `cert.pem` link.
- **`grintion-vault trust-cert` works without p11-kit.** The image has no
  `update-ca-trust`/`update-ca-certificates`, so the command copied the
  certificate and reported success without adding it to any store. The fallback
  appends or removes the PEM in `/etc/ssl/certs/ca-certificates.crt` and
  refreshes the CApath hash links. This is the supported way to trust a
  legitimate enterprise TLS proxy CA; it does not disable verification.
- **The clock is synchronized.** No NTP client or service existed, and stage 1
  never read the RTC. A stale VMware/QEMU RTC makes every certificate look
  expired or not yet valid (HSTS-preloaded sites such as Google then refuse to
  load) and makes signed `garb` indexes look expired. A supervised `timesync`
  service (`/etc/sv/timesync/run`, busybox `ntpd`, `/etc/ntp.conf`) is enabled
  by default, and `/etc/runit/1` falls back to `hwclock --hctosys`.
- **Non-default locales can be generated.** The image had no `localedef`, no
  `/usr/share/i18n` and no locale archive. `grintion-config set locale
  en_GB.UTF-8` wrote a name glibc could not load, so programs silently ran in
  the C locale and replaced non-ASCII glyphs with `?`. `localedef` and the
  locale sources are shipped now, and `grintion-config` generates and verifies
  the locale before changing `/etc/locale.conf`.
- **The virtual console translates UTF-8.** Runit stage 1 enables VT UTF-8 mode
  (`ESC % G`). The built-in 8x16 font already covers the CP437 box-drawing and
  block glyphs used by fastfetch's logo and htop's meters.

### Documentation

- `docs/DIAGNOSTICS.md` documents the clock, TLS, locale and pacman-database
  checks, including the meaning of `could not get file information`.
- `docs/SYSTEM-CONFIG.md` documents locale generation and the `timesync`
  service.

---

## [0.10.0] - 2026-11-07

Comprehensive system capabilities, boot-chain hardening, package ecosystem, bare-metal validation, and system handbook release.

### Added

- **Hardware, Wi-Fi & System Configuration (Phase 5):**
  - `grintion-hcl`: Hardware compatibility inspection and validation against curated database (`/etc/grintion/hcl.json`).
  - `grintion-config`: Unified TUI and headless CLI system configuration tool for timezones, locales, keymaps, hostnames, user accounts, runit services, and power policies.
  - `grintion-doctor --fix`: Automated safe repair for file permissions, loopback interfaces, dangling runit symlinks, stale package locks, and resolv.conf.
  - `grintion-watchdog`: Runit daemon watchdog enforcing restart thresholds (max 5 restarts in 60s) to prevent crash loops and alerting administrators.
  - `grintion-power`: CPU scaling governor configuration, ACPI platform thermal profile controls, and battery longevity threshold management.
  - `grintion-network` enhancements: WPA2/WPA3 enterprise authentication, MAC address randomization, prioritized roaming across saved SSIDs, DNS leak testing, and location profiles.
  - `grintion-cgroup`: cgroup v2 resource limit enforcement (`memory.max`, `cpu.max`, `pids.max`) and service dependency ordering.
- **Boot, Firmware & TPM Security (Phase 6):**
  - `grintion-secureboot`: Local MOK/Platform key pair generation, Authenticode EFI binary signing, signature verification, and MokManager enrollment staging.
  - `grintion-uki`: Unified Kernel Image builder packing kernel, initramfs, early microcode, cmdline, and os-release into single PE/COFF binaries.
  - `grintion-attest`: TPM 2.0 PCR measured boot baseline capture and verification.
  - `grintion-tpm-luks`: TPM 2.0 PCR-sealed LUKS2 disk encryption with automated unseal and clean interactive passphrase fallback.
  - `grintion-firmware`: EFI System Resource Table (ESRT) query tool and EFI capsule update stager.
  - `grintion-hibernate`: Hibernation preflight validation, swapfile resume offset calculation, and `/etc/grintion/resume.conf` generation.
  - `grintion-kernel` and `grintion-module-sign`: Multi-kernel Limine entry management and cryptographic module signature attachment.
  - Cloud and netboot image generation: `build/make-cloud-image.sh` and `build/make-netboot.sh`.
- **Package Ecosystem & Release Engineering (Phase 7):**
  - `garb` generation management: Atomic generation snapshots (`garb generations`) and complete system rollback (`garb rollback-generation <ID>`).
  - Package holds and pins: `garb hold`, `garb unhold`, `garb pin`, and `garb downgrade`.
  - Binary delta updates: `garb delta-create` and `garb delta-apply` for differential package deployment.
  - Mirror ranking: `garb mirror-rank` to benchmark latency and throughput across mirrors.
  - Dependency version constraints, virtual package `provides`, and `conflicts` checks.
  - Software Bill of Materials & vulnerability scanning: `grintion-audit` supporting SPDX 2.3 and CycloneDX 1.5 JSON SBOMs and CVE feed scanning.
  - Release channel switching: `grintion-channel` (`stable`, `beta`, `nightly`).
  - Reproducible build verification: `build/check-reproducibility.sh`.
- **Security Hardening (Phase 8):**
  - AppArmor profile suite in `/etc/apparmor.d/` (`bin.grintion-network`, `usr.bin.garb`, `usr.bin.browser-sandbox`) and `grintion-apparmor` management tool.
  - Application sandboxing: `grintion-sandbox` unprivileged Bubblewrap containerization with private namespaces, read-only root, and network dropping.
  - Auditd rule set and service (`/etc/sv/auditd/run`) with sudo session I/O logging (`/etc/sudoers.d/audit-log`) and `grintion-audit-log`.
  - File integrity monitoring: `grintion-integrity` baseline generation and boot-time tampering detection.
  - Malware and rogue SUID scanner: `grintion-scan`.
  - USBGuard and data-blocking: `grintion-usb` with mass-storage blocking and device authorization.
  - Encrypted secrets vault and CA trust management: `grintion-vault`.
  - Privacy dashboard: `grintion-privacy` for listening ports, active connections, and plain-English firewall rule explanations.
  - SSH brute-force defense shield: `grintion-shield`.
  - System security profiles: `grintion-security` (`workstation`, `server`, `kiosk`, `air-gapped`) with installer integration (`grintion-install --security-profile`).
- **Validation & Bare-Metal Verification (Phase 9):**
  - Bare-metal hardware test fleet catalog in `docs/HARDWARE-LAB.md` with test IDs `BM-TEST-001` through `BM-TEST-012`.
  - Automated cross-matrix test runner: `build/test-install-matrix.py`.
  - Fault injection testing suite: `build/test-fault-injection.py`.
  - Sustained soak and memory leak trend monitor: `build/test-soak.py`.
  - Performance benchmarking tool: `build/benchmark-performance.py`.
  - Parser mutation fuzzer: `build/fuzz-parsers.py`.
  - Automated test dashboard generator: `build/gen-test-dashboard.py`.
- **Performance, Documentation & Polish (Phase 10):**
  - Complete 10-chapter system handbook: `docs/HANDBOOK.md`.
  - Spanish language quickstart guide: `docs/HANDBOOK-ES.md`.
  - Published performance baselines: `docs/PERFORMANCE-BASELINES.md`.
  - Interactive onboarding tour: `bin/grintion-tour`.
  - Error-message catalog and troubleshooting assistant: `bin/grintion-help` and `/etc/grintion/errors.json`.
  - Sanitized bug-report bundle generator: `bin/grintion-report`.
  - Supervised in-memory ZRAM swap service: `/etc/sv/zram/run`.
  - Hardware I/O scheduler udev rules: `/etc/udev/rules.d/60-io-schedulers.rules`.
  - Man pages in `share/man/man1/` and shell completions for Bash and Zsh.
  - GitHub issue templates: `.github/ISSUE_TEMPLATE/`.

- **Release and package trust tooling:** `grintion-release-verify` checks ISO
  SHA-256 and optional detached Ed25519 signatures; `build/sign-release.sh`
  refuses to run without `GRINTION_RELEASE_KEY`.
- **`garb` transaction safety:** one mutating transaction per target root,
  durable `journal.jsonl`, `garb history`, `garb fsck`, fail-closed handling of
  a corrupt database, and stale-backup/incomplete-transaction checks.
- **Security diagnostics:** `grintion-security-report` with text/JSON posture
  output, `grintion-doctor --security`, and `grintion-hwinfo` redacted
  hardware inventory.
- **Installer encryption, custom layouts, and multi-filesystem:** LUKS2 root with
  a cryptsetup-capable installed initramfs and serial passphrase prompt, LUKS2 swap
  with a root-stored random key, LUKS2 encrypted `/home` (`--encrypt-home`), custom
  partitioning (`--custom`, `--root-part`, `--esp-part`, `--swap-part`, `--home-part`),
  dedicated `/home` partitions (`--home-size`), multi-filesystem roots (`ext4`, `btrfs`,
  `xfs`, `f2fs`), swap partition and swap file on root (`--swap-file` with automatic
  nodatacow on Btrfs), guided interactive TUI installation wizard (`--tui`, `--interactive`),
  automated dual-boot probing and Limine chainload entry generation, disk secure erase
  (`--secure-erase` via blkdiscard and zero-fill), removable/USB media installation
  (`--removable` / `--usb` without NVRAM modification), recovery partition provisioning
  (`--recovery-partition`, `--recovery-size`), preservation of `/home` across reinstalls
  (`--keep-home`), and answer files with schema 2 dry-run JSON.
- **Recovery, rollback, and migration tooling:** Btrfs snapshot management with
  direct active root rollback (`grintion-snapshot rollback <NAME>`) and pre-upgrade
  snapshots; boot health failure detection with interactive session verification
  (`grintion-boot-health verify-session`) and automated Limine auto-revert
  (`grintion-boot-health auto-revert`); standalone system/user backup and restore
  with SHA-256 manifests (`grintion-backup`); factory reset preserving home
  (`grintion-reset`); cross-release migration bundle tool (`grintion-migrate`);
  and Limine boot entry and password manager (`grintion-boot`).
- **Desktop, Wayland, and hardware management:** runit services for `greetd`
  (`/etc/sv/greetd`), `cupsd` (`/etc/sv/cupsd`), and `bluetoothd` (`/etc/sv/bluetoothd`);
  supervised display-manager supporting `greetd`, `lightdm`, `sddm`, and `gdm`
  with automatic service account provisioning; complete PAM stacks in `/etc/pam.d/`
  (`sddm`, `sddm-greeter`, `sddm-autologin`, `greetd`, `gdm-password`, `gdm-autologin`);
  accessibility manager (`grintion-a11y`); display scaling and multi-monitor manager
  (`grintion-display`); theme, appearance, and wallpaper manager (`grintion-theme`);
  device printing, bluetooth, and scanning manager (`grintion-devices`); first-run
  onboarding guide (`grintion-welcome`); and modular opt-in application profiles
  in `/etc/grintion/profiles.d/` (`browser`, `office`, `gaming`, `vmguest`, `dev`)
  via `grintion-apps`.
- **Build inputs:** Btrfs and device-mapper/LUKS kernel support, udev rules and
  database tools, D-Bus session data, and the in-tree userland needed by
  encrypted installs and graphical sessions.

### Changed

- The version is now **0.10.0** in `VERSION`, the live/installed banners,
  `grintion-desktop`, documentation and release metadata.
- Desktop profiles now include `xdg-desktop-portal` and their appropriate
  backend; Wayland profiles enable `seatd` and add human users to the `seat`
  group.
- Installed `/boot/efi` and `/.snapshots` are mounted by the `local` service; a
  `grintion-snapshot boot` entry uses the generated writable snapshot copy.

### Fixed

- `grintion-snapshot list` no longer depends on `/dev/fd` process substitution,
  which does not exist in the minimal installed image.
- Snapshot boot UUID lookup now handles Btrfs `findmnt` sources such as
  `/dev/mapper/grintion[/@]`.
- The image now ships `/usr/share/dbus-1`, so `dbus-run-session` can start;
  previously every graphical session bus failed before launching.
- Standalone udev runs without systemd as PID 1, and its control socket is
  checked by the session wrapper before a Wayland compositor starts.
- D-Bus session bus fallback in `etc/X11/xinit/xinitrc.d/10-grintion-dbus.sh`
  uses `dbus-daemon --session --fork` when `dbus-launch` is not installed,
  preventing "No session bus running" errors when starting X11 desktop sessions.
- Added PAM configurations (`etc/pam.d/*`) and automatic service account
  provisioning (`sddm`, `gdm`, `greeter`) for SDDM, GDM, and greetd.
- Fixed `grintion-install --dry-run` to allow unprivileged execution and redirect
  SMART temporary logs to `/tmp`.
- The installer test no longer deletes a disk when `--verify-only` is used.

### Verification

- `make check`: **92 passed**, including desktop profile, session, seatd, udev,
  installer custom partitioning/filesystems/encryption/TUI, recovery tools
  (`grintion-boot`, `grintion-backup`, `grintion-reset`, `grintion-migrate`,
  `grintion-boot-health`), desktop tools (`grintion-a11y`, `grintion-display`,
  `grintion-theme`, `grintion-devices`, `grintion-welcome`, `grintion-apps`),
  release-tool, `garb`, network and security-report checks.
- BIOS QEMU ext4 install passed and logged in after reboot; the installed guest
  reported `seatd` and `udev` running, `/run/seatd.sock` and
  `/run/udev/control` present, and a working `grintion-session` D-Bus.
- BIOS QEMU LUKS2+Btrfs install passed previously, including LUKS2 status,
  Btrfs root, yescrypt password, DHCP and snapshot create/list/boot-entry
  generation.
- The generated ISO was rebuilt from this tree. Its SHA-256 and BUILD-INFO are
  recorded below.

### Known limitations

- Roadmap Phases 1, 2, 3, and 4 are complete `[x]`. Phase 5 (Hardware, Wi-Fi and
  system configuration) is planned next.
- Real-hardware Wi-Fi roaming, power profiles, and watchdog service supervision
  are scheduled for Phase 5.
- Secure Boot, TPM, signed boot chains, and the physical-hardware testing matrix
  remain scheduled for Phases 6 through 9.

### Release

- 0.10.0 ISO: **149,438,464 bytes (143 MiB)**, SHA-256
  `6bc2967cef0a8d3679eb89d94f087a821f1fe6b1515d1e4afca9314b163bdf81`.
  `output/BUILD-INFO` records kernel `7d7b8d7e…`, live initramfs `53e0ed58…`,
  install initramfs `fa1d49c0…` and `git_commit=e5b7e46` (the tested working
  tree is uncommitted).

---

## [0.9.0] - 2026-11-06

Desktop audio, a verified i3 session and additional virtual network adapters.
This is a minor release: it adds functionality without changing the on-disk
format or any existing command-line interface.

### Added

- **Audio support:** the hardened kernel configuration now builds in the HDA
  controller, the Realtek/Analog/HDMI/Cirrus/Conexant/Sigmatel/VIA/CA0110/
  CA0132/CMEDIA/SI3054 codec parsers and USB audio. The image has no udev, so
  these are built in rather than auto-loaded as modules.
- **Desktop audio stack:** every desktop profile installs `pipewire`,
  `pipewire-pulse`, `pipewire-alsa`, `wireplumber`, `alsa-ucm-conf`,
  `sof-firmware` and `alsa-utils`; i3 and Sway add `pavucontrol`.
- **Session audio startup:** `etc/X11/xinit/xinitrc.d/20-grintion-audio.sh`
  creates a private `XDG_RUNTIME_DIR` if needed, unmutes card 0 `Master` and
  `PCM`, and starts PipeWire, WirePlumber and `pipewire-pulse` in order.
  LightDM's `Xsession-grintion` creates and exports the runtime directory
  before `dbus-run-session`.
- **Non-udev ALSA sink:** `etc/pipewire/pipewire.conf.d/50-grintion-alsa.conf`
  declares an `api.alsa.pcm.sink` on `plughw:0,0` (S16LE, 48 kHz, stereo), so
  PipeWire has a real default sink even though WirePlumber's ALSA monitor
  requires udev.
- **i3 session configuration:** `etc/i3/config` provides a terminal launcher,
  dmenu, workspaces, layouts, i3bar and a background, so the first session does
  not start the i3 configuration wizard.
- **Additional virtual NICs:** the kernel builds `8139cp`, `8139too` and
  `pcnet32`; `build/test-network.sh` and `make test-network` boot e1000,
  e1000e (q35), virtio-net-pci, rtl8139 and pcnet; `tests/boot_test.py` gained
  `--nic` and `--machine`.
- **VM guest guide:** `docs/VM-GUEST.md` documents pointer alignment
  (QEMU `usb-tablet`, VirtualBox USB Tablet, SPICE agent) and audio devices.

### Changed

- The version is now **0.9.0** in `VERSION`, `/etc/grintion/version`,
  `/etc/issue`, `/etc/motd`, `garb` and the current-facing documentation.
- `tests/desktop_audio_test.py` verifies a rendered session, the HDA card, the
  default PipeWire sink, native PipeWire playback (`pw-play`), direct ALSA
  playback (`aplay -D plughw:0,0`) and non-silent QEMU WAV capture.
- `README.md`, `docs/DESKTOP-GUI.md`, `docs/INSTALL.md`,
  `docs/VERIFICATION.md` and `docs/VM-GUEST.md` now state the 0.9.0 results.

### Fixed

- **QEMU audio capture used a duplex codec with a playback-only backend:**
  `hda-duplex` opens a capture stream, but `-audiodev wav` has no capture
  driver, so QEMU logged `Can not open 'adc'` and the guest had no usable
  playback. The probe and `docs/VM-GUEST.md` use `hda-output` for WAV capture.
- **The static PipeWire sink used raw `hw:0,0`:** raw hardware access left
  playback hung even though the sink was created and selected. The sink now
  uses `plughw:0,0`, and direct ALSA playback completes.
- **The probe could not read QEMU's WAV file:** QEMU leaves the RIFF and data
  sizes at zero until the VM exits, so Python's `wave` module rejected the
  file. The probe parses the RIFF chunks itself and treats a zero-sized data
  chunk as "everything to EOF".

### Tests

- 66 pytest cases (up from 65), including the kernel audio/NIC symbols, the
  desktop audio packages and the session hook.
- The i3 probe passed: Xorg, i3 and i3bar running; 999,348 non-black pixels;
  `PIPEWIRE_PWPLAY_RC=0`, `ALSA_APLAY_RC=0`; QEMU captured 87,055 frames with
  peak 11999; no taints, OOM kills or panics.
- The XFCE probe passed: `xfce4-session`, `xfwm4` and `xfce4-panel` running;
  1,023,950 non-black pixels; the same audio markers with 87,106 captured
  frames and peak 11999.
- The five-NIC matrix passed (`NETWORK_RC=0`): e1000, e1000e, virtio-net-pci,
  rtl8139 and pcnet each bound a driver, acquired DHCP `10.0.2.15` and passed
  the live-session, firewall and `grintion-doctor` checks.

### Known limitations

- KDE Plasma, GNOME, LXQt and Sway remain **unverified**. The image has no
  udev or logind, which Wayland input needs, and the current Arch Plasma set is
  Wayland-only.
- PipeWire 1.6.10, the Arch stable version at release, has an upstream
  `pipewire-alsa` drain lockup fixed in 1.6.11: `aplay -D pipewire` can play a
  file and then fail to exit. Native `pw-play` and direct `plughw` playback are
  verified. Upgrade to PipeWire 1.6.11 when it reaches the stable repositories.
- UEFI live boot and the installer were not rerun for this release; the 0.9.0
  source changes are desktop audio, i3, NIC configuration and the version bump,
  and BIOS live boot is covered by the NIC matrix.
- Secure Boot, LUKS, signature verification of the boot chain and bare-metal
  validation remain absent.

### Release

- The 0.9.0 ISO is 133,113,856 bytes (127 MiB) with SHA-256
  `b46f6851a56cf866da0780417053c47ab9b5b2f59b7d70cab93a4bb85bca737d`. It was
  built from the working tree before the release commit, so `output/BUILD-INFO`
  records `git_commit=4910c66`. The image exceeds the 100 MB git-file limit and
  is not committed; publish it as a Release asset if needed.

---

## [0.8.4] - 2026-11-05

Desktop verification pass. XFCE now renders with working keyboard and pointer
input in QEMU/KVM; KDE Plasma is explicitly unverified.

### Fixed

- **LightDM ignored its session wrapper:** Arch's uncommented `session-wrapper`
  in `/etc/lightdm/lightdm.conf` overrode the Grintion drop-in, so the XFCE
  session never received a D-Bus session bus. `grintion-desktop` now rewrites
  the main file as well, moves `logind-check-graphical` to `[LightDM]`, and
  `Xsession-grintion` starts the session under `dbus-run-session`.
- **Xorg started without input devices:** the image has no udev, so Xorg did
  not discover the keyboard or pointer. `grintion-xorg-input` now generates
  evdev `InputDevice` sections from `/proc/bus/input/devices` with
  `AutoServerLayout`; the display-manager service runs it before Xorg and
  `xf86-input-evdev` is part of the X11 profiles.
- **The LightDM greeter used `pam_unix` session credentials for a locked
  service account:** the greeter now has a permit-only PAM stack, matching its
  unauthenticated role.
- **The KDE profile referenced a removed binary:** Plasma 6.8 is Wayland-only
  and no longer ships `startplasma-x11`. The profile leaves `XINITRC` empty and
  points SDDM at the Wayland session instead of writing an X11 `.xinitrc`.

### Changed

- `README.md`, `docs/DESKTOP-GUI.md`, `docs/INSTALL.md` and
  `docs/VERIFICATION.md` now state that XFCE is verified and that KDE Plasma,
  GNOME, LXQt, Sway and i3 are not. `docs/PACKAGE-MANAGER.md` documents the
  remaining pacman provider/replacement prompt fragility.

### Tests

- 65 pytest cases (up from 64), including the KDE Wayland profile contract.
- A QEMU XFCE probe rendered the LightDM greeter and desktop, verified the
  `grintion-event*` keyboard and pointer devices, moved the cursor with an
  absolute QMP event, stressed CPU/RAM/file descriptors, and exercised
  `garb install jq`/`remove jq`. It recorded no kernel taints, OOM kills,
  panics or PAM failures. Killing Xorg returned to the LightDM greeter; the
  autologin session did not resume.
- BIOS and UEFI live boot and BIOS and UEFI install tests passed on the final
  ISO.

### Known limitations

- KDE Plasma is **not verified**. The current Arch Plasma set is Wayland-only
  and the image has no udev or logind, which Wayland input needs. GNOME, LXQt,
  Sway and i3 are also unverified.
- Xorg crash recovery returns to the greeter, not to the running user session.
- Secure Boot, LUKS, signature verification of the boot chain and bare-metal
  validation remain absent.

### Release

- The 0.8.4 ISO is 132,268,032 bytes (127 MiB) with SHA-256
  `f358b52596bd1b4aea144a281c341d23e3a76125b4027679652e569c62cbf127`. It was
  built from the working tree before the release commit, so `output/BUILD-INFO`
  records `git_commit=6d041c8`. The image exceeds the 100 MB git-file limit and
  is not committed; publish it as a Release asset if needed.

---

## [0.8.3] - 2026-11-03

Security and reliability pass over `SecurityProblems.txt`, plus the live-display
failure in `ProblemsWhenInstalling.txt` that 0.8.2 did not address. This is a
patch release: no on-disk format changes, and the only removed interface is the
installer's password arguments, which were unsafe by design.

### Fixed

- **Black live screen after the KMS driver took over:** `bochs-drm` and
  `simpledrm` deactivate `vgacon` when they initialize, but
  `CONFIG_DRM_FBDEV_EMULATION` was off, so `fbcon` never bound and the active
  VT was only the dummy console. The serial console kept working, which is why
  the serial-only boot tests did not catch it. The kernel now provides fbdev
  emulation, and `make test-display` boots the report's 4 GiB / 32 MiB VGA
  profile and fails if the frame stays black. The BIOS and UEFI boot tests also
  assert that a `frame buffer` vtconsole is bound.
- **Passwords exposed in the process list and shell history:**
  `grintion-install --password` passed the secret as an argument, and
  `openssl passwd -6 "$USER_PASSWORD"` exposed it again while hashing. Both
  options are gone. Passwords now come from the interactive prompt,
  `--password-stdin`/`--root-password-stdin`, or
  `GRINTION_USER_PASSWORD`/`GRINTION_ROOT_PASSWORD`, and hashing reads stdin.
- **`pam_faillock` was documented but never active:** the module was not copied
  into the image and `system-auth` did not reference it. The build now ships
  `pam_faillock.so` and `pam_wheel.so`, the auth stack enforces the existing
  `/etc/security/faillock.conf` policy, and runit stage 1 creates
  `/run/faillock`.
- **`su` was available to every account:** `pam_wheel.so use_uid trust` now
  restricts `su` to `wheel`, while root still passes through `pam_rootok`.
- **SHA-512 was the default new-password hash:** `login.defs` now uses
  `ENCRYPT_METHOD YESCRYPT`. The installer creates the account entries first and
  then sets passwords through the target's `chpasswd`, falling back to
  `openssl passwd -6 -stdin` only if that fails.
- **LightDM's service account had no shadow entry:** the base image lists
  `lightdm` in `/etc/passwd` but not in `/etc/shadow`, so `useradd` refused with
  "user already exists" and the entry was never repaired. LightDM's session
  child then failed in `pam_setcred` and the greeter exited with `Failed to
  establish PAM credentials: Critical error - immediate abort`. The image now
  ships a locked `lightdm` entry, and `grintion-desktop` adds a locked shadow
  entry for any existing service account that lacks one.

### Security

- **pacman package signatures are enforced and the keyring is pinned:**
  `SigLevel = Required DatabaseOptional` (Arch's own default) and
  `LocalFileSigLevel = Required`. `DatabaseRequired` was tested and reverted:
  Arch's official mirrors return 404 for `core.db.sig`/`extra.db.sig`, so
  requiring database signatures breaks `pacman -Sy` and every delegated
  install. Package signatures remain mandatory, and the Arch keyring copied
  into the image is pinned by `config/pacman-keyring.sha256`; the build fails
  if the host keyring does not match.
- **Signed indexes expire and cannot be replayed:** `garb repo-index` records a
  monotonic `index_version` and an `expires` timestamp (30 days by default,
  configurable with `--valid-days`). `garb update` refuses a missing, expired
  or older-than-cached index, so a captured signed index cannot be used to
  downgrade a client.
- **Packages cannot install setuid or setgid files:** `garb` rejects
  `S_ISUID`/`S_ISGID` modes when building and when installing, and masks the
  bits when applying file modes. Privileged binaries remain part of the base
  image's explicit `config/rootfs.setuid` list.
- **Unsigned kernel modules are rejected:** `CONFIG_MODULE_SIG_ALL=y` signs every
  module at build time and `CONFIG_MODULE_SIG_FORCE=y` refuses unsigned ones.
- **Smaller kernel surface:** `binfmt_misc` is compiled out. io_uring remains
  available but is disabled at runtime with `kernel.io_uring_disabled=2`:
  compiling it out requires `CONFIG_EXPERT`, which selects `CONFIG_DEBUG_KERNEL`
  and would weaken the existing no-debug contract.
- **Temporary filesystems cannot execute files:** `/tmp`, `/var/tmp` and
  `/dev/shm` are mounted `nosuid,nodev,noexec`. `GRINTION_PERSIST` is mounted
  `nosuid,nodev`, so the overlay's upper layer cannot inject privileged
  binaries or device nodes.

### Changed

- `grintion-install` usage, `docs/INSTALL.md`, `README.md` and `SECURITY.md`
  document the stdin/environment password flow and the new signature, PAM and
  mount settings.
- `docs/PACKAGE-MANAGER.md` documents index expiry/replay protection, the
  setuid policy and why pacman stays on `DatabaseOptional` (no published
  database signatures).

### Tests

- 53 pytest cases, including new tests for expired and replayed indexes,
  setuid package rejection (both build and install), installer argv rejection,
  PAM/faillock wiring and the kernel/mount contracts.
- `make test-display` covers the blank-framebuffer regression; the boot test
  asserts fbcon binding under BIOS and UEFI, and the install test uses stdin
  passwords end to end.

### Known limitation

The console, framebuffer, package installation and display-manager wiring are
verified. A rendered LightDM/XFCE session is **not** verified in this release:
the last full XFCE install reached the greeter, but it aborted in PAM and no
post-fix graphical screenshot was captured. The desktop profiles are
installation recipes, not proof of a working session.

### Release

- The 0.8.3 ISO rebuilt from this tree is 132,163,584 bytes with SHA-256
  `dc2d2b3b11241785146485171d49019cec309e1530ba547a54737b50df41d8b4`. It was
  built from this tree before the release commit, so `output/BUILD-INFO`
  records `git_commit=e92a69b`. The image exceeds the 100 MB git-file limit,
  so it is distributed as a GitHub Release asset rather than committed to the
  tree.

---

## [0.8.2] - 2026-11-02

Follow-up fixes for the field report in `ProblemsWhenInstalling.txt`. The
second pass reproduces the login-shell errors and the D-Bus warnings from the
report, keeps the console clean, and makes desktop package installation show
progress instead of appearing to hang.

### Fixed

- **`append_path: command not found` on every login:** a desktop installation pulls in packages whose `/etc/profile.d` snippets (for example `perlbin.sh`) call Arch's `append_path` helper. Grintion's `/etc/profile` never defined it, so a login shell printed one `-bash:` error and one `[CRITICAL]` line per call (ProblemsWhenInstalling.txt #8). `/etc/profile` now provides `append_path` while sourcing `/etc/profile.d`, then unloads it, matching Arch.
- **D-Bus warnings on the installed console:** `dbus-daemon` writes an `Unknown username`/`Unknown group` warning to standard error for every D-Bus policy that names an account created by `systemd-sysusers`, which does not exist here. The `dbus` service now logs to `/var/log/dbus.log`, so the warnings no longer interleave with the login prompt (ProblemsWhenInstalling.txt #7).
- **Missing D-Bus service accounts:** `grintion-desktop install` now creates the users named in `<policy user="...">` (polkitd, colord, avahi, ...) and the groups named in `<policy group="...">` (network) after the packages are installed. Previously those accounts were missing, so the daemons could not drop privileges even when they started.
- **Installer reported a desktop it did not install:** `--desktop` failures only printed a warning, then the closing summary said `desktop: xfce (ready on boot)` and the installer exited 0 (ProblemsWhenInstalling.txt #9). The installer now records the desktop result, reports `NOT installed` with the recovery command, and exits non-zero while still leaving the bootable base system in place.
- **A single slow mirror aborted the whole desktop transaction:** `grintion-desktop` now retries the package transaction once. pacman keeps completed downloads and rolls back a failed transaction, so the retry fetches only the missing packages.
- **The seeded pacman database claimed packages that were not in the image:** `build/seed-pacman-db.py` recorded the command-owning packages and their whole dependency closure, but only the command-owning packages' files were copied. Dependencies such as `glib2` were listed as installed while `libglib-2.0.so.0` was absent, so pacman skipped them and desktop scriptlets failed (`update-desktop-database: error while loading shared libraries`) while pacman still exited 0. Removing `--needed` in 0.8.1 fixed explicitly requested packages only, not their already-seeded dependencies. The seed step now omits any package whose declared shared libraries and binaries are all missing from the rootfs, so pacman installs those libraries as real dependencies.
- **Desktop installation looked hung:** `grintion-desktop` captured the entire `pacman` run in `$(...)` and printed it only at the end. A working 7-10 minute XFCE transaction showed a blank screen, which is why the report described Ctrl+C and a second install attempt (ProblemsWhenInstalling.txt #3, #4 and #9). The package manager output now streams to the console and to `/var/log/grintion-desktop.log`, and the command warns up front that it can take several minutes.

### Tests

- A login-shell test renders `etc/profile` against a temporary `/etc/profile.d` containing a `perlbin.sh` snippet and asserts `append_path` works without errors.
- Tests assert the `dbus` service redirects to `/var/log/dbus.log`, that `grintion-desktop` streams package output and provisions D-Bus accounts, and that the pacman seed drops entries whose libraries and binaries are all missing. The QEMU desktop probe covers the installer's `--desktop` path end to end.

---

## [0.8.1] - 2026-11-01

Fixes for the field report in `ProblemsWhenInstalling.txt`: a live boot with no
network address, `poweroff` hanging until the VM was forced off, and
`grintion-desktop install` reporting success while the display manager never
started.

### Fixed

- **`poweroff`, `reboot` and `halt` hung:** runit stage 3 force-stopped every service in `/var/service`, including the `agetty` that owned the console the command was typed on. `runsv` signals the whole process group, so the getty, the shell and the `poweroff` process died together and the machine stayed up with a dead console. Stage 3 now skips `agetty-*`, and the wrappers run the shutdown sequence in a detached session so a service stop cannot kill it. `-f` now skips the service shutdown instead of being ignored.
- **No network on first boot:** the `network` service scanned `/sys/class/net` and passed kernel pseudo interfaces to `dhcpcd` (`network: starting dhcpcd on eth0 sit0`). `sit0` has no carrier, so `dhcpcd` logged `sit0: unsupported interface type` and the real DHCP exchange on `eth0` was delayed past the first ping. The scan now lives in `network.lib.sh` (`network_wired_interfaces`) and keeps only `ARPHRD_ETHER` links that are not wireless.
- **`sv start display-manager` timing out:** display managers need the D-Bus system bus and the account `dbus-daemon` drops privileges to, neither of which exists without systemd. `grintion-desktop` now installs `dbus`, creates the account named in `system.conf` (`dbus` on current Arch, `messagebus` on older ones), and enables the new `/etc/sv/dbus` service before the display-manager service. The display-manager run script waits for the bus and logs when it is missing instead of exiting silently.
- **Packages that were never really installed:** the image ships a seeded pacman database that lists packages whose files were not copied into the rootfs (`dbus` was "installed" with no `/usr/bin/dbus-daemon`). With `--needed`, pacman skipped them and their dependencies, so package scriptlets failed (`libglib-2.0.so.0` not found) while the install reported success. `grintion-desktop` no longer passes `--needed`, so the requested packages and their dependencies are installed for real.
- **Misleading desktop install result:** `pacman` returns 0 even when package scriptlets fail, so a half-installed desktop still printed "installed successfully". `grintion-desktop` now counts the package manager's `error:` lines and explains them, verifies the display-manager and session binaries exist, and reports whether `display-manager` actually came up (with the tail of `/var/log/display-manager.log` when it did not).

### Changed

- `guide.md` documents the 0.8.0 `grintion-network` commands instead of the hand-written `wpa_passphrase`/`dhcpcd` recipe, and notes that the live shell appears before DHCP finishes.
- `make test-boot` now runs a plain `poweroff` and fails if the VM does not exit, so the shutdown hang cannot regress silently.

### Tests

- Interface filtering, the network service wiring, stage 3 getty handling and `poweroff` argument handling are covered by new tests.

---

## [0.8.0] - 2026-11-01

This release adds the networking, desktop-profile and installer work planned
as F1, F4 and F3 Stage 1.

### Added

- **Network configuration and Wi-Fi (F1):** `/etc/grintion/network.conf`, `network.lib.sh`, `grintion-network` (`status`, `set-static`, `connect`, `disconnect`, `wifi-scan`, `apply`) and an opt-in supervised `wpa_supplicant` service. The `network` service now applies DHCP/static configuration instead of running unfiltered `dhcpcd`.
- **Desktop profiles (F4):** `/etc/grintion/desktops.d/*.conf`, `grintion-desktop uninstall`, `list --json`, and `/etc/grintion/drivers.conf` for the GPU matrix.
- **Installer Stage 1 (F3):** `--swap-size MIB` creates a swap partition, and partition names come from `lsblk` after `partprobe` instead of a device-name suffix guess.
- **Regression tests:** network configuration, desktop profiles and installer argument handling.

### Security

- Wi-Fi credentials are written with mode `0600` to both `network.conf` and the generated `wpa_supplicant.conf`.

### Release

- The 0.8.0 ISO (127 MiB, SHA-256 `0d86610c97a73f20b297cf4049ffcbc392a879a5a3846cd5d92fa880ca429158`) passed the BIOS and UEFI live boot tests and the BIOS and UEFI install tests. It is published as a GitHub Release asset because it exceeds the 100 MB git-file limit.

LUKS full-disk encryption, custom partitioning, Secure Boot and ARM64 remain
roadmap items; they were not started.

---

## [0.7.0] - 2026-11-01

This release is a correctness pass over 0.6.1: every item in the handoff bug
report is addressed, and `garb` gains the missing lifecycle commands and safety
checks.

### Added

- **`garb clean`, `garb list`, `garb info --installed`, `garb verify --format json`:** cache purge, installed/upgradable listings, installed-only metadata and machine-readable integrity reports.
- **Package conflict detection:** installing a file already owned by another package is refused unless `--force` is used.
- **Local archive dependency resolution:** `garb install ./pkg.garb` now resolves and installs the archive's `[dependencies] runtime` entries from the loaded indexes, and fails fast when one is unavailable.
- **Full timezone database:** the live image ships `/usr/share/zoneinfo`, so the documented `ln -sf /usr/share/zoneinfo/Region/City /etc/localtime` step works.
- **UEFI installer test target:** `make test-install-uefi` runs the end-to-end install on OVMF.
- **Regression tests:** shutdown parsing, `limine-deploy`, reverse dependencies, local dependencies, conflicts, JSON verification, cache cleaning, malformed Garbfiles and symlinks to directories.

### Fixed

- **`limine-deploy`:** installs the kernel and initramfs referenced by `limine.conf` into `EFI/grintion/` (or aborts) instead of producing an unbootable ESP. New `--kernel`, `--initramfs` and `--asset-dir` options.
- **`shutdown`:** real option parsing (`-r`, `-h`, `-P`, `-H`, `-c`, `now`, `+MINUTES`, `HH:MM`); `-c` cancels instead of powering off, and `-h +5` schedules instead of acting immediately.
- **Power wrappers:** `poweroff`, `reboot` and `halt` run runit stage 3 first, so services stop cleanly and the random seed is saved.
- **`garb remove`:** refuses to remove a package that another installed package depends on unless `--force` is given.
- **`garb` rollback:** replaces a directory destination safely and keeps the backup directory when any restore step fails, instead of losing the originals.
- **`garb build`:** packages symlinks that point at directories instead of silently dropping them.
- **`garb` errors:** malformed TOML and bad integers print a `[-]` message rather than a Python traceback; unsigned repositories work with `--allow-unsigned` even when no `index.json.sig` exists.
- **Live root account:** `/etc/shadow` now ships `root:*:...` (locked) instead of an empty password field; console access still uses the `live-shell` bypass.
- **`display-manager` service:** `exec`s the daemon so runit supervises a live process, and `grintion-desktop` records the chosen DM in `/etc/grintion/display-manager` instead of regenerating a drifting run script.
- **`network` service:** starts `dhcpcd` only on wired interfaces, matching the documentation and avoiding wireless carrier timeouts.
- **`grintion-persist`:** requires root up front instead of failing halfway through formatting.
- **`grintion-desktop`:** fixed status reporting and no longer writes a bogus `exec sway` into `.xinitrc` (Sway is Wayland-only).
- **Early boot:** `live-init` and `install-init` share one `recovery.sh`, so the rescue shell is maintained in one place.
- **Version metadata:** `VERSION`, `/etc/grintion/version`, the `garb` version, README and current-facing docs all report 0.7.0.

### Security

- The live image no longer exposes a PAM account with a blank password. `su` and `login` require a real secret; the ephemeral console session is provided by `agetty --skip-login` + `live-shell`.

---

## [0.6.1] - 2026-10-31

### Fixed

- **System Power Wrappers (`poweroff`, `reboot`, `shutdown`, `halt`):** Deployed native busybox-backed power wrapper scripts to `/usr/bin/` and `/usr/sbin/`, completely preventing `System has not been booted with systemd as init system (PID 1)` errors and allowing clean, direct system restart and shutdown without requiring the `-f` flag.
- **Display Manager Logging & Crash Isolation:** Redirected display manager execution logs to `/var/log/display-manager.log` and added a 3-second restart cooldown, preventing runaway crash loops and terminal output interleaving on `tty1`.
- **LightDM System User & Greeter Auto-Configuration:** Automatically provisions the `lightdm` system user and group, creates required state/log directories (`/var/lib/lightdm`, `/var/log/lightdm`), and configures `greeter-session=lightdm-gtk-greeter` in `/etc/lightdm/lightdm.conf` during desktop installation and in the base rootfs.
- **X11 Magic Cookie Generator (`mcookie` & `util-linux`):** Added `mcookie` directly into `config/rootfs.required-binaries` and `util-linux` to desktop dependencies with an automatic `openssl` fallback generator in `/usr/bin/mcookie`, ensuring `startx` initializes Xauth security cookies and boots directly without manual intervention.
- **Automated Desktop Session Initialization (`.xinitrc`):** Enhanced `grintion-desktop` to automatically propagate the desktop session command (`exec startxfce4`, etc.) across `/etc/skel/.xinitrc`, `/root/.xinitrc`, and all existing user home directories with proper file ownership.
- **Installer Chrooted Environment:** Upgraded `grintion-install` to mount `/proc`, `/sys`, `/dev`, and `/run` with working DNS resolution before running desktop pre-installation, guaranteeing package installation and user account creation succeed on target disks.
- **Runit Service Path Compatibility (`SVDIR` and `/service`):** Exported `SVDIR=/var/service` in `/etc/profile` and established `/service -> /var/service` symlink in rootfs so `sv start <service>` and `sv status <service>` commands work reliably without requiring manual `/var/service/` path prefixes.

---

## [0.6.0] - 2026-10-31

### Added

- **Authentic Grintion-OS Visual Branding:** Deployed the official Unicode block logo across `/etc/grintion-logo.txt` (used by `fastfetch`), `/etc/issue.in` (live boot banner), `/etc/issue.installed.in` (installed boot banner), and `bin/grintion-persist`.
- **Desktop Environment Management (`grintion-desktop`):** Full interactive and scripted suite supporting **XFCE**, **GNOME**, **KDE Plasma**, **LXQt**, **Sway**, and **i3** with numeric (`1`–`6`) and name-based selection.
- **Automated Repository Synchronization:** Enhanced `grintion-desktop` to automatically synchronize package databases (`pacman -Sy`) before package installation, preventing missing database errors on freshly booted systems.

### Fixed

- **Clean Console Login Experience:** Isolated network service (`dhcpcd`) logging in `etc/sv/network/run` to `/var/log/dhcpcd.log`, eliminating terminal prompt interleaving and avoiding displaced login prompts on `tty1`.
- **Package Conflict Resolution (`--overwrite '*'`):** Passed `--overwrite '*'` to `pacman` during package installation and upgrades in `garb` and `grintion-desktop`, safely handling pre-bundled shared libraries without transaction commit failures.
- **Primary Console Routing:** Swapped kernel boot console order to `console=ttyS0,115200 console=tty0` so `tty0` (display screen and keyboard) is the primary interactive console.
- **Panic-Proof Early Boot:** Hardened `init/live-init` and `init/install-init` with error traps and persistent shell restart loops to prevent PID 1 kernel panics.

---

## [0.5.4] - 2026-10-26

### Fixed

- **Authentic Grintion-OS Logo:** Replaced placeholder banner across `/etc/grintion-logo.txt`, `/etc/issue.in`, `/etc/issue.installed.in`, and `bin/grintion-persist` with the authentic Grintion-OS block emblem.
- **Console Login Output Cleanliness:** Redirected background `dhcpcd` logs in `etc/sv/network/run` to `/var/log/dhcpcd.log` so network carrier/lease negotiation messages no longer spill over the active login prompt on `tty1`.

---

## [0.5.3] - 2026-10-24

### Fixed

- **Pacman File Conflict Resolution (`--overwrite '*'`):** Configured `garb` and `grintion-desktop` to pass `--overwrite '*'` to pacman during package installations and upgrades. This eliminates `error: failed to commit transaction (conflicting files)` when installing packages (such as Xorg, X11 libraries, FreeType, Fontconfig) whose shared libraries were pre-bundled into `/usr/lib/` during base image creation.
- **Unit Test Updates:** Updated `tests/test_garb.py` (`test_pacman_backend_translation`) to verify `--overwrite '*'` argument passing.

---

## [0.5.2] - 2026-10-23

### Fixed

- **Desktop Installer (`grintion-desktop`) Package Resolution:** Fixed standard output leakage in `detect_gpu_drivers` where informational log messages (e.g. `[*] Generic / VESA display detected`) were captured into package arrays, causing pacman transaction failures (`target not found: [*]`, `Generic`, `/`, `VESA`, `display`, `detected`). Information logs are now cleanly directed to `stderr`.
- **Interactive Desktop Menu Selection:** Added support for numeric choices (`1` for XFCE, `2` for GNOME, `3` for KDE Plasma, `4` for LXQt, `5` for Sway, `6` for i3) in addition to environment names.
- **VM Network Documentation:** Added documentation in `README.md` and `docs/INSTALL.md` noting the `Intel PRO/1000 MT Desktop (82540EM)` adapter type recommendation in VirtualBox for instant automatic network configuration.

---

## [0.5.1] - 2026-10-21

### Fixed

- **Primary Console Routing (`console=tty0`):** Swapped console ordering in `build/build-iso.sh`, `bin/grintion-install`, and `bin/limine-deploy` from `console=tty0 console=ttyS0,115200` to `console=ttyS0,115200 console=tty0`. In Linux, the last `console=` parameter becomes `/dev/console` (primary standard input/output). Placing `tty0` last ensures that the display screen and keyboard are the primary interactive console on VirtualBox, VMware, and physical hardware, while still mirroring kernel log messages over serial (`ttyS0`).
- **Emergency Rescue & Kernel Panic Prevention:** Hardened `init/live-init` and `init/install-init` with an interactive shell loop and an early exit trap (`trap 'rescue ...' EXIT ERR`). If an error or out-of-memory condition occurs during early boot, PID 1 no longer exits with `exitcode=0x00000100` (`Kernel panic: Attempted to kill init!`), but instead stays active and presents an interactive emergency shell on the screen.
- **Virtual Machine Hardware Guidelines:** Added VM memory and hardware configuration guidelines to `docs/INSTALL.md` noting the minimum 2048 MB RAM requirement for live overlay decompression.

---

## [0.5.0] - 2026-10-4

### Added

- **Desktop & GUI Support:**
  - New `grintion-desktop` utility for managing, installing, and configuring graphical desktop environments and window managers: **XFCE**, **GNOME**, **KDE Plasma**, **LXQt**, **Sway**, and **i3**.
  - Hardware graphics driver auto-detection (`grintion-desktop drivers`) supporting Intel, AMD/Radeon, NVIDIA, QEMU/KVM VirtIO, VMware, and VirtualBox.
  - Installer integration: `grintion-install --desktop <env>` supports pre-installing a desktop environment directly onto the target disk.
  - Runit `display-manager` service template in `/etc/sv/display-manager` to supervise LightDM, SDDM, or GDM.
  - Comprehensive documentation in `docs/DESKTOP-GUI.md`.
- **Package Manager & Pacman Backend:**
  - The live image bundles **pacman** with `/etc/pacman.conf`, official Arch Linux repositories (`core`, `extra`), the Arch public keyring, and gpg helpers.
  - `build/seed-pacman-db.py` seeds `/var/lib/pacman/local` with packages shipped in the image and their dependency closures.
  - `garb` delegates `install`, `remove`, `update`, `search`, `info`, `verify`, and `upgrade` to `pacman` (with `--noconfirm` for non-interactive commands).
- **Network & Diagnostics:**
  - `etc/resolv.conf.head` supplies fallback public resolvers (`1.1.1.1`, `8.8.8.8`) prepended by `dhcpcd` to prevent early-boot DNS resolution race conditions.
  - `grintion-doctor` reports missing runtime binaries, sudo policy plugin availability, and version contract integrity.
  - Interactive bash provides helpful hints when attempting to launch desktops (`startx`, `sway`, etc.) or unknown commands.

### Fixed

- **Filesystem Mounts (`/etc/mtab`):** Added symlink `/etc/mtab -> /proc/self/mounts` in `build/make-rootfs.sh`. This resolves pacman's `could not determine filesystem mount points` and `CheckSpace` transaction commit failures on overlay roots.
- **Sudoers Plugin:** Shipped `/usr/lib/sudo/sudoers.so` so `sudo` can load its policy plugin without failing before PAM authentication.
- **Python Compatibility:** Fixed `re.split` maxsplit keyword usage in `build/seed-pacman-db.py` to prevent Python 3.13+ deprecation warnings.

### Verified

- Verified end-to-end pacman transactions in QEMU:
  - `garb update` cleanly downloads and verifies Arch official databases.
  - `garb install jq` installs `oniguruma` and `jq 1.8.2-1`.
  - `jq --version` runs correctly.
  - `garb remove jq` cleanly removes installed packages.


---

## [0.4.0] - 2026-9-28

The first supported release: a console-only x86_64 system that boots from a
hybrid BIOS/UEFI ISO, runs from an overlay, installs to a disk, and uses a
package manager with signed repository indexes.

### Added

- **Kernel:** Linux 6.12.114 built from kernel.org source with localversion
  `-grintion` and `config/kernel-hardened.config`; the required-symbol contract
  is enforced by `build/check-kernel-config.sh`.
- **Boot:** hybrid ISO9660 image with Limine 8.7.0 for BIOS and UEFI, plus a
  recovery-shell entry that starts `/bin/sh` without runit.
- **Live system:** the complete root is a read-only initramfs lower layer with a
  tmpfs overlay upper layer; `grintion-persist` can place the upper layer on an
  ext4 partition labelled `GRINTION_PERSIST` so changes survive reboot.
- **Installer:** `grintion-install` repartitions a whole disk with GPT, creates
  a 512 MiB FAT32 ESP and an ext4 root, copies the live system, creates one
  `wheel` user, writes `/etc/fstab` by UUID, and installs Limine. Interactive,
  unattended and `--dry-run` modes are supported.
- **Init:** runit with `runsvdir` supervision; services for two local gettys, a
  serial getty, DHCP, the nftables firewall, syslog and a local hook.
- **Package manager:** `garb` 1.0 with Ed25519-signed indexes, per-file
  SHA-256 verification, runtime dependencies, safe extraction, transactional
  install/rollback, upgrade, removal and integrity verification.
- **Hardening:** BPF syscall, kexec, hibernation and `/dev/mem` disabled at
  build time; io_uring disabled and Yama ptrace scope 2 at runtime; restricted
  `dmesg` and kernel pointers; protected links, FIFOs and regular files; core
  dumps disabled; default-drop nftables input policy; PAM faillock
  configuration.
- **Documentation:** installation, build, architecture, package-manager,
  verification, roadmap, third-party and security documents for the 1.0.0
  release.
- **Tests:** static checks (`make check`), `garb` unit/integration tests, live
  BIOS/UEFI boot tests, and an end-to-end installer test that reinstalls,
  reboots from disk, logs in and verifies networking.

### Changed

- The live userland is assembled from an explicit required-command list; a
  missing command fails the build instead of producing a partial image.
- PAM uses a single working `system-auth` stack; password changes and `sudo`
  work on installed systems.
- The installer writes account databases directly instead of relying on
  `useradd` inside a minimal chroot.
- Kernel, live initramfs and installed initramfs are built as separate,
  reproducible-metadata artifacts; `BUILD-INFO` records their hashes.
- Documentation now states the project's real boundaries: the userland is
  curated from the build host, not bootstrapped from source.

### Removed

- Legacy `src/garb`, `dist/` packages, `rootfs_overlay/` and the old
  `packages/*/Garbfile` manifests for unshipped GUI components.
- The `autotest` service is no longer shipped in the live image. The installer
  test drives `grintion-install` explicitly over the serial console.
- The unenabled `wpa_supplicant` runit service. Wi-Fi remains a manual setup
  documented in [docs/INSTALL.md](docs/INSTALL.md).

### Security

- The installed system locks root by default; administrative work goes through
  the created `wheel` user and `sudo`.
- The live image intentionally provides passwordless root on the console. It is
  an ephemeral installation medium, not a hardened workstation image.
- No Secure Boot, verified boot, disk encryption, mandatory access control or
  independent security audit is included. See [SECURITY.md](SECURITY.md).

### Known limitations

- No hosted package repository and no signed release artifacts.
- No installer support for encryption, LVM, dual boot or custom partitioning.
- No ARM64 build, graphical desktop, Wi-Fi roaming service or automatic
  updates.
- The userland version is whatever the Arch build host provides; builds are not
  bit-for-bit reproducible across hosts.

---

## Historical development snapshots

These entries are preserved from the alpha period. They are historical records,
not a description of 1.0.0: several items (multi-architecture images, Flatpak /
Snap / AppImage sandboxing, GUI packages, BLAKE3 ledgers) were planned or
prototyped but were **not shipped**. Use the 1.0.0 sections above and the
current documentation as the source of truth.

---

## [0.3.0-alpha] - 2026-9-19

### Fixed

- Expanded the live rootfs from about 70 to 120+ commands, including `clear`,
  `reset`, `tput`, `ssh`, `scp`, `sftp`, `ssh-keygen`, `ssh-agent`, `whoami`,
  `groups`, `pgrep`, `pkill`, `watch`, `nc`, `ifconfig`, `route`,
  `wpa_passphrase`, `vim`, `zip`, `fsck`, `mkswap`, `lscpu`, `fuser`, `lsof`,
  `hexdump`, `stty`, `expr`, `seq`, `nice`, `nohup`, `flock` and `timeout`.
- The build now reports missing binaries instead of silently skipping them.
- Deployed the terminfo database so `clear`, `reset`, `tput`, `nano`, `vi` and
  other terminal-aware programs work.
- Added `/etc/sudoers` with `wheel` support and secure defaults.
- Added `/etc/ssh/ssh_config` for the OpenSSH client.
- Added `/etc/nsswitch.conf` for user, group and DNS lookups.
- Added `/etc/os-release`, `/etc/shells` and a generated machine ID.

---

## [0.2.0-alpha] - 2026-9-11

### Added

- **Networking:** `dhcpcd` with a runit service, `wpa_supplicant`, `wpa_cli` and
  `iw` for manual Wi-Fi setup, plus `curl`, `wget`, `ping`, `ss`, `dig`,
  `nslookup` and `rfkill` in the live image.
- **Commands:** process, user, editor, module, hardware, text-processing,
  archive and power-management utilities.
- **Drivers:** kernel modules deployed into the image and loaded at boot, with
  udev-less coldplug through sysfs uevents.
- **Fastfetch:** login banner configuration and a Grintion-OS ASCII logo.
- **Installer:** copies the kernel and installed initramfs to the target and
  writes the ESP entry to `/etc/fstab`.
- **Persistence:** `grintion-persist` warns before using a small partition.
- **GUI manifests (not shipped in 1.0.0):** Garbfiles for Xorg, Wayland, i3,
  sway, openbox, Xfce, Plasma, SDDM, Mesa, ALSA and linux-firmware.

---

## [0.1.0-alpha] - 2026-9-10

### Added

- Initial independent OS specification on a vanilla Linux kernel and the MISS
  philosophy: Minimalist, Independent, Secure, Stable.
- `garb` package manager with install, remove, update, search, verify and a
  declarative `Garbfile` format. The sandbox and multi-format package support
  described in the original notes was planned, not shipped.
- runit three-stage init: `/etc/runit/1` mounts and sysctls, `/etc/runit/2`
  supervises `/var/service`, `/etc/runit/3` stops services and syncs.
- Live RAM environment with gettys, syslog, a network service and the
  `grintion-install` / `grintion-persist` tools.
- Hybrid BIOS/UEFI ISO build with Limine and xorriso.
- Initial README, SECURITY, CONTRIBUTING and LICENSE documents.
