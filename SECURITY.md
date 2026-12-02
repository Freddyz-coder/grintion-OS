# Security policy

Grintion-OS is a small Operating system with defensive defaults. It is not a
hardened, audited, or verified-boot platform. This document states what the
current source tree provides; the most recent image built from this tree is
0.24.0. It also records the limits of that protection and how to report a problem.

## Supported versions

| Version | Supported |
| --- | --- |
| 0.24.x | Security fixes on a best-effort basis |
| 0.23.x | Security fixes on a best-effort basis |
| 0.22.x | Security fixes on a best-effort basis |
| 0.21.x | Security fixes on a best-effort basis |
| 0.20.x | Security fixes on a best-effort basis |
| 0.19.x | Security fixes on a best-effort basis |
| 0.18.x | Security fixes on a best-effort basis |
| 0.17.x | Security fixes on a best-effort basis |
| 0.16.x | Security fixes on a best-effort basis |
| 0.15.x | Security fixes on a best-effort basis |
| 0.14.x | Security fixes on a best-effort basis |
| 0.13.x | Security fixes on a best-effort basis |
| 0.12.x | Security fixes on a best-effort basis |
| Earlier versions | No |

There is no long-term-support branch and no guaranteed response time. Security
fixes are published as a new release; there are no automatic updates.

## Reporting a vulnerability

Open a **private** security advisory:

<https://github.com/Freddyz-coder/grintion-OS/security/advisories/new>

Do not open a public issue for an unfixed vulnerability. Include:

- the affected version (`cat /etc/grintion/version`) and architecture;
- the contents of `output/BUILD-INFO` if you built the image yourself;
- a minimal reproducer and the impact you observed;
- whether the issue affects the live image, an installed system, the installer,
  or `garb`.

Reports are handled on a best-effort basis by the maintainers. There is no bug
bounty and no formal disclosure deadline.

---

## Security properties

### Boot and kernel

- Linux 6.12.114 is built from kernel.org source. `make kernel` verifies the
  tarball against `config/linux-6.12.114.tar.xz.sha256`, which is derived from
  kernel.org's signed checksums.
- `config/kernel-hardened.config` disables the BPF syscall, kexec, hibernation
  and `/dev/mem`, and enables Yama, hardened usercopy and strict devmem.
  `binfmt_misc` is compiled out and io_uring is disabled at runtime with
  `kernel.io_uring_disabled=2`. `build/check-kernel-config.sh` fails the build
  if a required symbol is dropped.
- Every loadable module is signed by the build; `CONFIG_MODULE_SIG_FORCE=y`
  rejects unsigned modules. Third-party out-of-tree modules will not load.
  Every shipped command line also carries `module.sig_enforce=1`.
- Kernel lockdown is compiled in (`CONFIG_SECURITY_LOCKDOWN_LSM=y`) with a
  forced integrity floor (`CONFIG_LOCK_DOWN_KERNEL_FORCE_INTEGRITY=y`). Live,
  installed, recovery and UKI command lines request
  `lockdown=confidentiality`; an entry that omits the parameter still cannot
  fall below integrity mode.
- Early boot fails closed. The initramfs recovery shell exists only when the
  command line carries `grintion.recovery=1`; a missing recovery helper, a
  missing `runsvdir`, or three failed LUKS passphrases powers off instead of
  handing an unauthenticated shell to the console. Only the installed recovery
  entry sets the opt-in flag, and that entry is distinct from the normal boot
  entry.
- The live ISO boots an unsigned kernel and initramfs through Limine for broad
  hardware compatibility. On installed systems, Unified Kernel Images (UKI)
  and Secure Boot with user-enrolled Machine Owner Keys (MOK) are supported via
  `grintion-secureboot` and `grintion-uki`, alongside TPM 2.0 PCR attestation
  (`grintion-attest`).

### Runtime

`/etc/runit/1` applies `/etc/sysctl.d/99-grintion.conf`. The effective settings
include:

| Setting | Value |
| --- | --- |
| `kernel.randomize_va_space` | 2 |
| `kernel.dmesg_restrict` | 1 |
| `kernel.kptr_restrict` | 2 |
| `kernel.yama.ptrace_scope` | 2 |
| `kernel.perf_event_paranoid` | 3 |
| `kernel.unprivileged_bpf_disabled` | 1 |
| `kernel.kexec_load_disabled` | 1 |
| `vm.mmap_min_addr` | 65536 |
| `vm.unprivileged_userfaultfd` | 0 |
| `net.core.bpf_jit_harden` | 2 |
| io_uring | Disabled at runtime (`kernel.io_uring_disabled=2`) |
| binfmt_misc | Compiled out (`CONFIG_BINFMT_MISC=n`) |
| `fs.protected_symlinks`, `fs.protected_hardlinks` | 1 |
| `fs.protected_fifos`, `fs.protected_regular` | 2 |
| `fs.suid_dumpable` | 0 |
| `kernel.core_pattern` | `/dev/null` |

`devtmpfs` creates the initial device nodes and BusyBox `mdev` applies
`/etc/mdev.conf`. The standalone udev service later populates `/run/udev` for
libinput and desktop tools. The setuid list is explicit in
`config/rootfs.setuid` and applied at build time. Stage 1 writes sysctl
failures to `/var/log/sysctl.log` and reports them on the console; it no longer
silently ignores a profile that partly failed to apply.

### Security profiles

`grintion-security set <profile>` is a fail-closed operation for the
`workstation`, `server`, `kiosk` and `air-gapped` profiles:

1. It applies the USB data policy and loads the AppArmor profiles.
2. It validates the generated nftables ruleset with `nft -c`, applies it, and
   writes `/etc/grintion/firewall.nft` only after the kernel accepts it.
3. It writes the profile file and `security.conf` atomically.
4. It re-checks the active profile, firewall chain, AppArmor enforcement, USB
   state and audit availability. A failed control rolls back the profile
   configuration and the previously active firewall rules.
5. For `air-gapped`, it also enables the supervised `airgap` service, which
   holds every non-loopback interface down, flushes addresses and soft-blocks
   radios. Verification requires the output chain to be `drop`, the service
   state to exist and no non-loopback interface to be up. Applying this
   profile disconnects an SSH session; use the local console.

`--config-only` writes the profile files without applying live controls. Image
builds and tests use it; it is not a claim that the controls are active.
`grintion-security apply-firewall` is the boot-service entry point and applies
the policy recorded in `security.conf`. The firewall service falls back to
`/etc/nftables.conf` if the profile ruleset cannot be generated, so a broken
profile update does not leave the system with no ruleset.

**Audit availability:** the base image ships the audit userspace (`auditd`,
`auditctl`, `ausearch`, `aureport`), focused rules and the `auditd` runit
service. `auditd` creates `/var/log/audit/audit.log` when the service starts;
`/var/log/audit` is mode 0750 and service diagnostics are written root-only to
`/var/log/audit/auditd.log`. The service also queries `auditctl -s` and refuses
to report healthy unless the kernel audit subsystem is enabled. If the userspace
is removed from a custom image, the service refuses to fake success and the
security profile reports auditd as unavailable rather than claiming a running
trail. Rules cover identity and PAM changes, privilege transitions, kernel
modules, mounts, ptrace, BPF, namespaces, file-handle syscalls, firewall and
USBGuard policy, package trust and the package database.

SSH host keys are machine identity. The image build removes any inherited
`ssh_host_*` files, and the installer runs `ssh-keygen -A` in the target and
enforces mode `0600` on the private keys. `grintion-security-report` fails if
`sshd` is present without host keys or if a private key is readable by group or
other.

### Accounts and access

- The live image logs in as `root` on the console without a password through
  `agetty --skip-login` and `live-shell`. The PAM root account is locked (`*`
  in `/etc/shadow`), so `su` and `login` do not accept a blank password. This
  console bypass is deliberate for an installation medium and is not a property
  of installed systems.
- The installer creates one administrative user in `wheel`. Root is locked
  unless `--root-password-stdin` (or `GRINTION_ROOT_PASSWORD`) is supplied.
- `sudo` is restricted to `wheel`; `/etc/sudoers` is mode `0440`.
- PAM uses `pam_faillock`; the configuration is in `/etc/security/faillock.conf`
  and `/etc/pam.d/system-auth`, and `/run/faillock` is created by runit stage 1.
  Console logins go through `login(1)` on installed systems.
- `su` is restricted to `wheel` with `pam_wheel.so`; `sudo` is restricted to
  `wheel` in `/etc/sudoers`. New password hashes use yescrypt
  (`ENCRYPT_METHOD YESCRYPT`).

### Network

- The default nftables ruleset drops unsolicited inbound traffic, allows
  loopback, established/related traffic, DHCP replies and ICMP, and permits all
  outbound traffic. A security profile can replace it with a stricter
  generated ruleset; `grintion-security verify` checks the active chain marker,
  not just the file on disk.
- The network daemons enabled at boot are `dhcpcd` on the detected wired
  interfaces and, when `grintion-network connect` has configured Wi-Fi, the
  supervised `wpa_supplicant` service. Wi-Fi credentials live in
  `/etc/grintion/network.conf` and `/etc/wpa_supplicant/wpa_supplicant.conf`,
  both mode `0600`. There is no SSH server, web server or remote administration
  service enabled by default.
- The image contains the OpenSSH client, not `sshd`.

### Packages

- `garb` verifies an Ed25519 signature over the exact `index.json` bytes before
  parsing it. Trust is rooted in `/etc/garb/keys/*.pub`.
- A signed index carries an `index_version` and an `expires` timestamp. `garb
  update` refuses missing, expired or replayed (older-version) indexes, so a
  captured old index cannot be served to downgrade clients. Expiries more than
  90 days in the future are rejected, and `repo-index --valid-days` is capped
  at 90. Index, signature and cache writes are atomic, and an unreadable cached
  index fails closed rather than being silently replaced.
- Repository indexes and signatures are read through size caps (64 MiB and
  16 KiB). Package archives are streamed to a temporary file, checked against
  the declared size and SHA-256, and atomically renamed into the cache. The
  downloader rejects archives larger than 2 GiB.
- Archive validation rejects duplicate paths, more than 200,000 members,
  metadata larger than 4 MiB, more than 8 GiB of expanded payload, unsafe
  symlinks and setuid/setgid payloads before extraction. Every declared file is
  re-hashed; undeclared files and path traversal are rejected. Installation
  preflights free space and refuses to fill the target filesystem. The base
  image's setuid list is applied separately by the build.
- A failed transaction restores replaced files and removes files installed
  during the attempt; an incomplete restore keeps the backup and reports its
  path. Installs refuse files owned by another package, and removal refuses to
  break a reverse dependency, unless `--force` is used.
- No repository key is trusted by default and no repository is configured.
- The image also contains **pacman** as an external backend for `garb`. It
  verifies Arch packages against the Arch public keyring with
  `SigLevel = Required DatabaseOptional`, matching Arch's own default. Database
  signatures cannot be required because the official mirrors do not publish
  `core.db.sig`/`extra.db.sig` (both return 404); `DatabaseRequired` breaks
  `pacman -Sy`. The keyring is pinned by
  `config/pacman-keyring.sha256`. It does not use garb's signed
  indexes, per-file checks or rollback guarantees. Package scripts and hooks run as root.
  Filesystem mount resolution is tracked via `/etc/mtab -> /proc/self/mounts`.

### Telemetry

There is none. The base image contains no analytics, crash reporting, or
phone-home service.

---

## Non-properties and accepted risks

These are explicit design limits, not bugs to be reported as vulnerabilities:

- **Secure Boot & verified boot out of the box.** The default installation media does not
  include a third-party (e.g. Microsoft-signed) shim. Secure Boot requires enrolling
  local MOK keys via `grintion-secureboot` and building signed UKIs.
- **Live persistence passphrase is the only key.** `grintion-persist` creates
  LUKS2 by default and never stores the passphrase. Plain ext4 remains
  available with `--no-encrypt`; it is not the default. Losing the passphrase
  loses the overlay, and an attacker at an unlocked live console can still read
  the mounted overlay.
- **Mandatory access control scope.** The kernel is built with AppArmor,
  securityfs is mounted at boot, and the `apparmor` runit service loads every
  profile in `/etc/apparmor.d`. Profiles confine the network manager, `garb`
  and `browser-sandbox` with explicit denials for credentials, host keys,
  kernel memory, raw block devices and dangerous capabilities.
  `grintion-apparmor verify` checks that the kernel actually loaded them in
  enforce mode. Arbitrary desktop applications and individual X11 clients are
  not confined by default; system-wide enforcing SELinux is experimental.
- **X11 client isolation.** Xorg starts with `-nolisten tcp -nolisten local`
  and MIT-MAGIC-COOKIE authentication, and `Xwrapper.config` permits only the
  local console user. This blocks remote and abstract-socket access, but X11
  clients running as the same user share a display and are not isolated from
  each other. Use a Wayland session when client isolation is required.
- **No package-level signatures.** A compromised repository signing key
  compromises every package in that repository.
- **The pacman backend trusts Arch upstream.** It trusts Arch official repositories
  and the copied Arch public keyring rather than a dedicated Grintion key. Upstream
  packages and hooks may assume systemd for service enablement.
- **Audit depends on the daemon starting.** Kernel audit support and rules are
  built in, and the image ships `auditd`/`auditctl`. If the service is stopped
  or its userspace is removed from a custom image, records are not written to
  `/var/log/audit/audit.log`; a security profile reports auditd as unavailable
  rather than claiming a running audit trail.
- **Auto-revert is a bootloader edit, not a filesystem rollback.**
  `grintion-boot-health` can switch Limine to an existing snapshot/recovery
  entry after repeated failures, but it does not restore files or prove that
  the alternate entry boots on the current hardware.
- **An air gap is software enforcement.** The `air-gapped` profile drops all
  non-loopback traffic, holds interfaces down and soft-blocks radios, but it
  does not remove firmware radios, hardware side channels or physical access
  risks. Treat it as defence in depth, not as a certified air gap.
- **Security-profile application is not one atomic kernel transaction.**
  nftables rules are validated before loading and configuration is rolled back
  on failure, but a power loss between loading rules and writing state can
  leave the running firewall and the on-disk profile out of sync. Re-run
  `grintion-security set` or `apply-firewall` after an interrupted change.
- **No third-party security audit.** The code has not been independently
  reviewed by a third-party security firm. `grintion-release-audit` is an
  automated artifact and runtime audit, not a substitute for external review.
- **Physical access without encryption defeats the model.** When LUKS2 encryption is not
  enabled at install time, physical access permits root access.
- **The live medium is not private.** Console root is passwordless by design,
  and everything in the RAM overlay is lost on poweroff.
- **No automatic background updates.** Operators must initiate package upgrades and
  rebuild images themselves.
- **Host-dependent userland.** The live userland is copied from the Arch build
  host; its patch level is whatever the host provides. See
  [docs/BUILDING.md](docs/BUILDING.md).

## Supply chain

| Input | Verification |
| --- | --- |
| Linux tarball | SHA-256 in `config/linux-6.12.114.tar.xz.sha256`, from kernel.org's signed `sha256sums.asc` |
| BusyBox, runit, dhcpcd, bc | SHA-256 in `config/tools.sha256` |
| Limine assets | Vendored under `tools/limine/`; verify them against the upstream 8.7.0 release |
| Host userland | Trusted as installed by the host package manager; `make check` verifies required commands exist |
| `garb` repositories | Ed25519 index signature and per-file SHA-256 |
| Release artifact (ISO) | SHA-256 checksum; a detached Ed25519 signature when an operator signs the release using `make sign-release` and `GRINTION_RELEASE_KEY`. `grintion-release-verify` checks checksums and detached signatures. |
| Arch packages (pacman backend) | Arch public keyring, pinned by `config/pacman-keyring.sha256`, with `SigLevel = Required DatabaseOptional` (Arch publishes no `.db.sig`) |

`make check` verifies shell syntax, Python compilation, executable bits,
required host commands, documentation links, absolute home paths, and the
`garb`/diagnostics test suites. It does not verify host package signatures.

`grintion-security-report` (also reachable as `grintion-doctor --security`)
reports the runtime posture without changing it. It exits 0 by default and
`--strict` exits 1 on any warning. A warning is not a vulnerability report; see
[docs/DIAGNOSTICS.md](docs/DIAGNOSTICS.md).

## Hardening the image yourself

- Remove `garb` and Python if you do not need package management.
- Replace the default nftables ruleset before enabling any inbound service.
- Set a root password and use `sudo` only where needed.
- Use `grintion-install --encrypt` during installation to ensure LUKS2 disk confidentiality at rest.
- Rebuild the kernel with your own configuration fragment and keep
  `build/check-kernel-config.sh` in the loop.
