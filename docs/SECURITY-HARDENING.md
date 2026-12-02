# Grintion-OS Security Hardening Architecture

This document describes the defense-in-depth security model implemented in Phase 8 of Grintion-OS.

## 1. Security Profiles

Grintion-OS supports four system security profiles managed via `grintion-security`:

| Profile | Target Environment | Firewall Policy | AppArmor Mode | USB Policy | Network | Audit Trail |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`workstation`** | Desktop / Workstation | Drop unsolicited inbound | Enforce shipped daemon profiles | Allowed | Enabled | Enabled (`auditd`) |
| **`server`** | Hardened Headless Server | Strict inbound drop; no service ports opened by default | Enforce all | udev + USBGuard block mass storage; HID allowed | Enabled | Enabled (`auditd`) |
| **`kiosk`** | Display / Single-app Kiosk | Strict inbound drop | Enforce all | udev + USBGuard block mass storage; HID allowed | Enabled | Enabled (`auditd`) |
| **`air-gapped`** | Offline / Classified | Drop all network traffic | Enforce all | udev + USBGuard block mass storage; HID allowed | Disabled (interfaces held down, radios blocked) | Enabled (`auditd`) |

The security profile can be chosen during installation via `grintion-install --security-profile <PROF>` and inspected at any time with `grintion-security status` or `grintion-security-report`.

`grintion-security set <PROF>` applies live controls by default: USB policy,
AppArmor load plus `verify`, and a generated nftables ruleset. It writes
configuration only after those steps succeed and then re-checks the running
state; a failed control rolls back the profile files and the previous firewall.
Use `--config-only` when staging an image or in tests that cannot load kernel
policy. `verify` checks the active `nft list ruleset` chain marker, AppArmor
enforcement, the USB config, and auditd availability instead of trusting the
configuration file alone.

For `air-gapped`, `set` additionally enables the supervised
`/etc/sv/airgap` service. The service puts every non-loopback interface down,
flushes its addresses, soft-blocks all radios and re-checks the links every
five seconds so dhcpcd or NetworkManager cannot revive one. `verify`
additionally requires the output chain to have `policy drop`, the service link
and runtime state to exist, and every non-loopback interface to be down.
Switching to a networked profile stops the service, restores the radios that
were unblocked before the air gap and brings the linked network service back
up. An install created with `--security-profile air-gapped` links the service
in the target, so the first boot is already locked down. Apply the profile
from the local console: it disconnects an SSH session.

**Auditd is shipped and enabled in the base image.** The image includes
`auditd`, `auditctl`, `ausearch` and `aureport` with their library closure,
focused rules under `/etc/audit`, and a runit service that starts the daemon at
boot. Rules for binaries and paths absent from a minimal image are filtered by
the auditd service at boot instead of making `auditd` fail to start; the rootfs
generates `/etc/audit/audit.rules` from `rules.d` so the loaded policy cannot
drift from the source rules. Profile verification checks the daemon and
`auditctl -s` state.

## 2. Mandatory Access Control (AppArmor)

AppArmor is compiled into the kernel (`CONFIG_SECURITY_APPARMOR=y`), the boot
command line selects it (`security=apparmor apparmor=1`), enables kernel
auditing (`audit=1`) and requests kernel lockdown
(`lockdown=confidentiality`). `/etc/runit/1` mounts
securityfs, and the `apparmor` runit service loads every profile at boot. A
profile file that is not loaded confines nothing, so do not treat the files in
`/etc/apparmor.d/` as enforcement evidence by themselves.

- Profiles:
  - `bin.grintion-network`: confines the network manager while allowing
    netlink, DHCP and Wi-Fi helpers. Denies credential files, raw disks, boot
    files, kernel memory, MAC policy and dangerous capabilities.
  - `usr.bin.garb`: confines package installation. Package managers need broad
    filesystem write access, so the boundary is credentials, host keys, boot
    files, raw block devices, kernel memory, `/sys` and `/proc/sys` writes, and
    capabilities such as `sys_admin`, `sys_module` and `sys_rawio`.
  - `usr.bin.browser-sandbox`: confines browser processes to their own config,
    cache, downloads, X11 and D-Bus paths. SSH/GPG keys, cloud tokens, host
    private keys, raw devices and kernel memory are explicitly denied.
- Profiles use `flags=(attach_disconnected,mediate_deleted)`, and every
  sensitive-path `deny` rule overrides inherited abstractions. The rootfs build
  parses every profile with the real `apparmor_parser` and fails closed on a
  syntax error.
- Manage them with `grintion-apparmor status`, `grintion-apparmor load-all`,
  `grintion-apparmor verify`, `grintion-apparmor enforce <profile>` and
  `grintion-apparmor complain <profile>`. `verify` fails unless the kernel has
  loaded the profiles in enforce mode; `status` separates on-disk profiles from
  kernel-loaded profiles.
- Inspect the running kernel with `aa-status` (loaded profiles, modes and
  per-process labels) and `aa-unconfined` (unconfined processes that own
  network sockets; `--paranoid` includes established connections). Both are
  read-only and fail closed when securityfs or `/proc` cannot be read.
- An experimental SELinux configuration remains at `/etc/selinux/config`; it is
  not the default MAC implementation.

The image requires GNU gzip 1.12 or newer and fails the rootfs build on an
older host. `zgrep` before 1.12 allows arbitrary file writes through crafted
filenames (CVE-2022-1271). The full companion set (`zgrep`, `zegrep`, `zfgrep`,
`zdiff`, `zcmp`, `zless`, `zmore`, `gzexe`, `znew`, `zforce`) ships from the
same package, and `cmp` is required for `zcmp`.

## 3. Application Sandboxing (`grintion-sandbox`)

- Applications and risky network clients (browsers, document viewers) can be wrapped using `grintion-sandbox`:
  - Private mount, user, and PID namespaces.
  - Read-only root filesystem (`--ro-bind / /`).
  - Private temporary storage (`/tmp` tmpfs).
  - Explicit home shielding: prevents reading `~/.ssh`, `~/.gnupg`, and `/root`.
  - Network isolation toggle: `--no-net` drops all outbound network connectivity.

## 4. Audit Logging & Privileged Tracing

- `/etc/audit/rules.d/grintion.rules` and `/etc/sv/auditd/run` monitor identity files, PAM and security policy, sudoers, SSH and AppArmor configuration, kernel modules, mounts, ptrace, BPF, namespaces, file-handle syscalls, firewall and USBGuard policy, package trust and the package database. The image ships `auditd`, `auditctl`, `ausearch` and `aureport`, and the service starts at boot. Records land in `/var/log/audit/audit.log`; `/var/log/audit` is mode 0750 and the service runs with umask 0077 so its diagnostics are root-only.
- Rules naming binaries or paths absent from the minimal image are filtered during the rootfs build; `auditd` fails closed on a malformed rule, so the build validates the resulting file before enabling the service.
- The service is not considered healthy merely because the daemon process exists. It runs `auditctl -s` and requires the kernel audit subsystem to report `enabled 1` or `enabled 2`; otherwise it logs the status and enters a failed supervision state.
- Sudo I/O logging is configured separately via `/etc/sudoers.d/audit-log` and does not depend on auditd.
- Inspect available logs with `grintion-audit-log` or `grintion-audit-log --sudo` when the relevant daemon or sudo I/O files exist.
- `grintion-release-audit artifact` independently re-derives the released ISO's
  checksum, `BUILD-INFO` hashes, boot command lines, set-ID allowlist, SSH
  host-key hygiene, AppArmor profiles and audit policy from the artifact.
  `grintion-release-audit runtime` checks the running system. It is an
  automated audit, not a third-party review; see
  [INDEPENDENT-AUDIT.md](INDEPENDENT-AUDIT.md).

## 5. File Integrity Baseline (`grintion-integrity`)

- Records SHA-256, mode, owner, group and size for critical binaries and configuration (`/bin`, `/sbin`, `/usr/bin`, `/usr/sbin`, `/etc/grintion`, PAM/sudo/AppArmor configuration, `/etc/shadow`, `/boot`).
- Initialized with `grintion-integrity init`; the baseline is written atomically with mode 0600 and refuses to save if a monitored file cannot be hashed.
- Verified at boot or on-demand with `grintion-integrity check`. It reports modified, added, removed, size-changed and mode-changed files separately. A newly added setuid/setgid bit is reported as a privilege change even when the file hash is unchanged.
- A missing or corrupt baseline exits with status 2 rather than being treated as clean.

## 6. Anti-Malware & SUID Scans (`grintion-scan`)

- Inspects suspicious world-writable paths (`/tmp`, `/var/tmp`, `/dev/shm`) for unauthorized SUID/SGID binaries.
- Checks network interfaces for unauthorized promiscuous mode sniffing.
- Integrates with `rkhunter` and `chkrootkit` if installed.

## 7. USB & Thunderbolt Protection (`grintion-usb`)

- `grintion-usb block-data` installs a udev rule and a USBGuard policy that
  deny interface class `08` (mass storage), deauthorizes storage devices that
  are already connected, and sets root hubs to leave new devices unauthorized.
  HID, hub, video and smart-card interfaces stay allowed.
- `grintion-usb status` reports the installed udev rule, USBGuard policy,
  connected storage devices and their authorization state. Enforcement is only
  reported when all three agree.
- The `server`, `kiosk` and `air-gapped` profiles apply this policy and verify
  it before writing profile state. `grintion-security-report` distinguishes an
  installed policy from a running USBGuard daemon.
- Supports manual device authorization and revocation (`grintion-usb authorize <DEV>`).

## 8. Secrets Vault & Trust Store (`grintion-vault`)

- Portable symmetric encrypted key-value vault (`grintion-vault set <KEY> <VAL>`, `grintion-vault get <KEY>`).
- Cryptographic multi-pass file shredding (`grintion-vault shred <FILE>`).
- System CA trust store management (`grintion-vault trust-cert <CERT>`, `untrust-cert <NAME>`).

## 9. Privacy Dashboard (`grintion-privacy`)

- Visualizes listening sockets, exposed non-loopback ports, active outbound network connections, camera/microphone availability, and human-readable firewall rule explanations.

## 10. SSH Brute-Force Shield (`grintion-shield`)

- Daemon monitoring authentication failures (`/etc/sv/grintion-shield/run`).
- Automatically blacklists abusive IP addresses via `nftables` or `/etc/hosts.deny` upon exceeding retry thresholds.

## 11. X11 Access Control

- `startx` uses `/etc/X11/xinit/xserverrc`, which starts Xorg with
  `-nolisten tcp -nolisten local`. This removes the TCP listener and the
  abstract-namespace socket; clients must use `/tmp/.X11-unix` and present the
  per-session MIT-MAGIC-COOKIE.
- `grintion-desktop` writes the same flags into LightDM's
  `xserver-command` and SDDM's `[X11] ServerArguments`, so graphical logins do
  not reopen the remote transports. The files are written after package
  installation because pacman can replace `xserverrc`.
- `etc/X11/xinit/xinitrc.d/05-grintion-x11-security.sh` runs `xhost -` to keep
  the server access-control list enabled and makes `$XAUTHORITY` mode 0600.
- `Xwrapper.config` sets `allowed_users = console`; only the local console user
  may start Xorg. `needs_root_rights = yes` is required because the image has no
  logind, so Xorg runs as root. That is an accepted limitation, not a claim of
  rootless X11.
- X11 is not a security boundary between clients running as the same user.
  These controls stop remote and other-user connections; they do not isolate a
  compromised X11 client from the rest of the session. Use the Wayland
  profiles or `grintion-sandbox` when client isolation is required.

## 12. Fail-Closed Boot and Kernel Lockdown

- `init/recovery.sh` is shared by the live and installed initramfs. A failure
  halts by default. A recovery shell is opened only when the kernel command
  line contains the exact token `grintion.recovery=1`; the flag is parsed with
  whitespace anchors so a substring in another parameter cannot enable it.
- The normal live entry, installed entry and UKI command lines carry
  `rd.shell=0`. The installed recovery entry carries
  `grintion.recovery=1`; `init/install-init` checks that opt-in before the
  `rd.shell=0` halt branch, so an explicit recovery selection still reaches the
  shell while ordinary LUKS exhaustion powers off.
- A missing `/recovery.sh` from either initramfs halts instead of executing
  `/bin/sh`. If `runsvdir` is missing, stage 2 opens a shell only in explicit
  recovery mode and otherwise halts.
- The kernel enables `CONFIG_SECURITY_LOCKDOWN_LSM=y` and
  `CONFIG_LOCK_DOWN_KERNEL_FORCE_INTEGRITY=y`. Every shipped boot entry requests
  `lockdown=confidentiality`; the forced integrity floor prevents a later or
  hand-edited entry from silently disabling lockdown.
- `grintion-security-report` checks the effective `/proc/cmdline` for the LSM,
  module-signing and fail-closed parameters, reads the active lockdown level
  from `/sys/kernel/security/lockdown`, verifies `nosuid,nodev,noexec` on the
  temporary filesystems, checks audit rule coverage and validates SSH host-key
  permissions.

## 13. Privacy and Anti-Forensic Defaults

Privacy is not a mode the user has to enable. The shipped configuration makes
the following choices for every install:

- **MAC randomization is on and stable by default.** The `network` service
  derives a locally administered address from a per-install seed
  (`/var/lib/grintion/privacy/mac-seed`, `0600`) and applies it before DHCP.
  Each wired interface and each Wi-Fi SSID keeps its own address across
  reboots, so DHCP reservations, captive portals and switch port-security keep
  working while the hardware address and vendor OUI stay hidden. On Wi-Fi the
  service sets that address on the interface before association and enables
  pre-association scan randomization. This is the interface-level path that
  works on drivers which allow a MAC change and degrades visibly on those that
  do not, unlike wpa_supplicant's version-dependent `mac_addr=3` setting. Randomizing on
  every boot is available with `mac_randomize = true` (or
  `network set-mac-randomization <iface> random`); `false`/`off` restores the
  hardware address. A driver that rejects the change logs it and keeps the
  hardware address; it is not reported as protected. `grintion-security-report`
  includes a read-only `privacy-defaults` check for the RAM history wiring,
  the DHCP hostname policy and the live IPv6 `addr_gen_mode`.
- **Interactive shell history is memory-only and usable.**
  `etc/grintion/privacy.lib.sh`, sourced by `/etc/profile.d/90-grintion-privacy.sh`
  and `/etc/bash.bashrc`, keeps one history file per user under `/dev/shm`
  (`0700` directory, `0600` file). Terminals share it, so history and up-arrow
  work for the session, but nothing reaches disk and reboot clears it. If
  `/dev/shm` is not a tmpfs, history is disabled instead of falling back to the
  root filesystem. Users can override `HISTFILE` in `~/.bashrc`; sudo I/O
  logging and auditd remain active independently of shell history.
- **Other tools leave no disk history either.** Vim keeps marks, registers,
  search/jump history and crash-recovery swap files in a per-user `0700`
  directory under `/dev/shm` (`/etc/vimrc`), and the environment variables for
  Python's readline history (3.13+), Node's REPL, `sqlite3`, `psql`, `mysql`,
  `redis-cli` and `gdb` point at the same RAM directory. The tools keep their normal history within the session;
  none of it reaches `$HOME`. If `/dev/shm` is not tmpfs, each path is set to
  `/dev/null` instead of a disk dotfile. User-level configuration can still
  override an individual tool.
- **DHCP does not advertise the machine name.** `dhcpcd.conf` no longer sends
  the system hostname and uses `nohook hostname`, so a server-supplied
  `host_name` cannot rename the machine either. DHCP reservations continue to
  work through the stable random MAC rather than through a leaked hostname.
- **Wi-Fi association details are not written to the service log.**
  `wpa_supplicant` runs with `-q`, which keeps warnings and errors but drops
  the info-level SSID/BSSID association lines, and the service logs only the
  interface name, not the network name.
- **IPv6 addresses do not embed the hardware MAC.** The sysctl profile selects
  RFC 7217 stable-privacy interface identifiers (`addr_gen_mode=3`) in addition
  to temporary addresses, so a SLAAC address on a link configured before
  `dhcpcd` runs still does not expose the NIC's hardware address.
- **The base sysctl profile** (`/etc/sysctl.d/99-grintion.conf`) already
  disables core dumps (`core_pattern=/dev/null`, `suid_dumpable=0`), restricts
  kernel pointers and unprivileged `dmesg`, keeps Yama `ptrace_scope=2`, blocks
  unprivileged BPF and enables IPv6 temporary addresses. These apply at every
  boot, including the live session.
- **ICMP replies are narrowed.** `drop_inbound` accepts only `echo-request`,
  `destination-unreachable`, `time-exceeded` and `parameter-problem`. Timestamp
  and address-mask queries, which disclose uptime and network layout, fall
  through to the default drop policy.
-  **Persistence and swap are encrypted by default.** Live persistence is
  LUKS2 unless `--no-encrypt` is passed, and `--encrypt` encrypts root plus the
  swap partition it creates. The live root itself is an in-memory overlay, so a
  live session leaves no root filesystem on disk.

These defaults reduce what is left on disk; they are not an anonymity system.
The following remain observable by design or by protocol:

- NTP uses unauthenticated UDP 123 to the configured pool, revealing the source
  address and a coarse time zone. It stays enabled because a wrong clock breaks
  TLS and package signature checks.
- DNS is sent to the configured resolvers in plaintext unless the user chooses
  an encrypted resolver; the DHCP-provided servers are used first.
- Saved Wi-Fi pre-shared keys are stored in root-only mode-0600 files under
  `/etc/grintion` and `saved-networks.d`; they are not encrypted at rest. A root
  compromise or a backup of `/etc` exposes them.
- Auditd, sudo I/O logs, service logs, `wtmp` and the firewall counters are
  retained intentionally as a security trail. They are not cleared at boot.
- Root can read DMI UUIDs, disk serial numbers and the stable MAC seed. Disk
  encryption protects those at rest, not from a compromised root session.
- The stable MAC is linkable across networks by design, so DHCP reservations
  and captive portals keep working; choose `mac_randomize = true` when
  unlinkability matters more than a stable lease.

## 14. Boot Health and Auto-Revert (`grintion-boot-health`)

- The `boot-health` service records one attempt at boot and marks the boot good
  after a session is confirmed or a stable window passes.
- Attempt counters are updated under a lock, parsed as bounded numbers, and
  replaced atomically. A corrupt or partial counter cannot turn into an
  unbounded boot loop.
- Three failed attempts write `failed`, log the result, and rewrite the Limine
  default entry to an existing snapshot or recovery entry. The edit is
  validated and replaced atomically, with a `.pre-boot-health` backup.
- This is a bootloader selection change only. It does not restore a root
  filesystem, verify that the alternate entry boots, or replace
  `grintion-snapshot` rollback. The variable overrides
  `GRINTION_BOOT_HEALTH_STATE` and `GRINTION_LIMINE_CONF` exist for tests and
  recovery environments.

