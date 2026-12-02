# Package manager

`garb` is Grintion-OS's package manager. It is a single Python 3 program that
operates on a target filesystem root, so the same command manages the live
overlay, an installed disk, or a staging directory:

```sh
garb --root /mnt install demo-hello
```

Version 0.24.0 provides signed repository indexes, per-file SHA-256 verification,
runtime dependency resolution, staged multi-package plans, a transaction lock, a
durable journal, package generations, and content rollback from verified cached
archives (`garb rollback-generation`). It also provides binary delta updates
(`garb delta-create`/`delta-apply`), enforced pins and holds, downgrades, mirror
ranking, and an fsck command. Rollback refuses when the exact archived digest is
unavailable; it never claims that a database-only change restored files.

---

## Commands

| Command | Purpose |
| --- | --- |
| `garb update` | Fetch `index.json` and `index.json.sig` from every configured repository and verify the signature before parsing. |
| `garb search QUERY` | Search available and installed packages. |
| `garb info PACKAGE` | Show version, description, license, architecture, dependencies and file count. |
| `garb install PACKAGE...` | Install packages and their runtime dependencies, including the dependencies of a local `.garb` archive. Accepts names or archive paths. |
| `garb install --upgrade PACKAGE` | Replace an installed package with the index version. |
| `garb upgrade [PACKAGE...]` | Upgrade every installed package, or only the named ones. |
| `garb remove PACKAGE...` | Remove packages. Refuses to break another installed package's dependency, or to delete files whose hashes no longer match, unless `--force` is used. |
| `garb verify [PACKAGE...]` | Re-hash every installed file and report modifications. `--quick` checks presence only; `--format json` emits a machine-readable report (native backend only). |
| `garb list [--upgradable\|--available]` | List installed packages (default), packages with a newer index version, or repository packages. Native backend only. |
| `garb info PACKAGE [--installed]` | Show package metadata; `--installed` refuses to fall back to repository data (pacman maps this to `-Qi`). |
| `garb clean` | Remove cached repository indexes and downloads. Native backend only. Run `garb update` before the next install. |
| `garb generations` | List historical system package generations. |
| `garb rollback-generation ID [--force]` | Restore changed package content and database state from cached archives whose SHA-256 matches the generation, or from the current signed index when it names the same digest. Packages added later are removed. Refuses when an exact archive is unavailable; `--force` allows removal of locally modified files. Use `grintion-snapshot` for a whole-root filesystem rollback. |
| `garb hold [PACKAGE...]` | Hold packages against direct, dependency-selected, and `install --upgrade` changes. `garb upgrade` skips held packages. |
| `garb unhold [PACKAGE...]` | Remove hold on packages. |
| `garb pin SPEC` | Pin a package to `version` or `version-release` (e.g. `openssl=3.0.12` or `glibc=2.38-1`). The resolver enforces the pin for explicit requests, dependencies and `install --upgrade`; `garb upgrade` skips the pinned package. |
| `garb downgrade PKG VER` | Downgrade to an exact version from a signed index or a single verified cache archive. Honors pins and holds; overrides are explicit. |
| `garb mirror-rank` | Measure and rank repository mirror latencies. |
| `garb delta-create --old A --new B --out D` | Create a binary delta patch between two package versions. |
| `garb delta-apply --old A --delta D --out B --index INDEX --key PUBKEY [--package NAME]` | Reconstruct a target package from an old package and a delta patch. The rebuilt archive must match the signed index entry; the delta's own metadata is not trusted on its own. |
| `garb history [--limit N] [--format json]` | Show the durable transaction journal (`started`, `committed`, or `failed` with a `partial` flag). |
| `garb fsck [--hash] [--format json]` | Check database structure, duplicate ownership, missing/tampered files, incomplete journal records and leftover rollback backups. |
| `garb build GARBFILE [-o DIR]` | Build one package archive from a `Garbfile`. |
| `garb repo-build SRCDIR OUTDIR` | Build every `SRCDIR/*/Garbfile` into `OUTDIR`. |
| `garb repo-index DIR [--key KEY] [--valid-days DAYS] [--index-version N]` | Write `index.json` for the archives in `DIR`, optionally signing it. Indexes expire after 30 days by default. |
| `garb keygen DIR [--force]` | Create an Ed25519 key pair (`private.pem`, `public.pem`). Refuses to overwrite an existing key without `--force`. |
| `garb sign-index INDEX --key KEY` | Sign an existing `index.json`. |
| `garb version` | Print the tool version. |

The global `--root` option must appear before the subcommand. All paths below
are relative to that root.

`garb delta-create` only accepts a new archive in the canonical `garb build`
format, and `garb delta-apply` refuses to write `--out` unless the reconstructed
archive's SHA-256 matches the package entry in a signed `index.json`. The delta
metadata is untrusted input; `--index` and `--key` are required.

`garb clean` empties `/var/cache/garb/repos/`; the installed database in
`/var/lib/garb/db.json` is untouched. `garb update` refreshes the cache.
`garb list` and `garb clean` read the native database/cache; they do not report
or purge packages installed by the pacman backend. Use `pacman -Q`, `pacman
-Qu` and `pacman -Sc` for those. A local `.garb` archive always selects the
native backend because pacman and apk cannot read the format.

---

## External backend delegation

`garb` uses an installed package manager as an external backend. The current
image ships **pacman**; `apk` is supported by the translator but is not
installed. When the backend is present, `garb` executes it with the mapped
arguments and returns its exit status. No Grintion-hosted repository is needed.

**Backend status:** The bundled pacman backend works with the dated Arch Linux
Archive snapshot. The image ships `core.db`, `extra.db` and `multilib.db` from
that immutable snapshot, so direct `sudo pacman -S firefox` resolves without a
separate `-Sy`. Before a mutating `garb` transaction, `garb` repairs `/etc/mtab`
to point at `/proc/self/mounts`; this prevents pacman's `CheckSpace` from
aborting with `could not open file: /etc/mtab: Permission denied`. Automated
non-interactive transactions pass `--noconfirm` by default.

### Progress output

On a terminal, delegated `install`, `upgrade`, `remove` and `update`
transactions use `grintion-pkg-progress` instead of pacman's `::` output. The
renderer resolves the transaction with `pacman -Sp` first, then prints the
operation, package count, total download size, a progress bar, downloaded
bytes, transfer rate, ETA, percentage and the active package. The full pacman
transcript is written to `/var/log/garb-pacman.log` so a failure can still be
diagnosed. In captured or non-interactive output the transaction stays raw,
unless `GRINTION_PROGRESS=1` is set; `GRINTION_PROGRESS=0` disables the UI.
The same renderer is used by `grintion-install` and the desktop pre-install.

The local pacman database is seeded from the build host by
`build/seed-pacman-db.py`. Every package that owns a path present in the image
is recorded with that path, and partially present packages have their complete
shared-library set copied in before the entry is written. This prevents both
`exists in filesystem` conflicts and pacman skipping a package that still has
a missing `.so`. Unowned udev rules/helpers and the host's GLib schema and
D-Bus service trees are removed so later desktop packages install their own.
`garb` still retries a transaction with `--overwrite` limited to the exact
conflict paths it reports; security-sensitive paths are refused. See
[VERIFICATION.md](VERIFICATION.md).

Package changes to `/` require root. Run `garb install firefox` as `sudo garb
install firefox` (or use `sudo pacman -S firefox`); a non-root invocation now
fails with an explicit root-required message instead of pacman's misleading
`/etc/mtab: Permission denied`. The base image uses the `network` runit service
(dhcpcd), not NetworkManager; check it with `sv status /var/service/network` and
`ip addr`. Installing a desktop profile adds NetworkManager and switches the
service link to `/var/service/NetworkManager`, which is what the desktop network
applets use. On an existing desktop install, repair the link with
`sudo grintion-desktop network`.

Fresh images already contain the snapshot sync databases. If a custom root is
missing one, the first delegated operation downloads it automatically;
`garb update` remains the explicit way to refresh them. Package names are
normalized to Arch's lowercase names, and familiar aliases are mapped:
`kde-plasma` to `plasma-meta`, `network-manager` to `networkmanager`,
`alsamixer` to `alsa-utils`, and `nvim` to `neovim`. A target pacman cannot find
produces a hint pointing at `garb search` and `grintion-desktop install`.
Direct pacman needs the Arch package name, so use `pacman -S alsa-utils`; the
`alsamixer` alias is a `garb` convenience.

```sh
garb --backend auto install htop     # delegate if pacman/apk is installed
garb --backend native install htop   # force the signed-repository backend
garb --backend pacman install htop   # explicit backend
```

| `garb` | `pacman` | `apk` |
| --- | --- | --- |
| `update` | `-Sy` | `update` |
| `search QUERY` | `-Ss QUERY` | `search QUERY` |
| `info PACKAGE` | `-Si PACKAGE` | `info PACKAGE` |
| `install PACKAGE...` | `-S --noconfirm PACKAGE...` | `add PACKAGE...` |
| `remove PACKAGE...` | `-R --noconfirm PACKAGE...` | `del PACKAGE...` |
| `verify PACKAGE...` | `-Qkk PACKAGE...` (`-Qk` with `--quick`) | `audit PACKAGE...` |
| `upgrade` | `-Su --noconfirm` | `upgrade` |
| `upgrade PACKAGE...` | `-S --noconfirm PACKAGE...` | `upgrade PACKAGE...` |

Rules and limits:

- `--backend auto` is the default. It auto-detects `pacman`, then `apk`, only
  when the target root is `/`. On a staging root, delegation is opt-in so the
  host package database is never touched by accident.
- `--backend pacman` or `--backend apk` requires that binary; the
  `GARB_BACKEND_BIN` environment variable can point at an alternate executable.
  `GARB_BACKEND` sets the default, and `GARB_BACKEND=native` forces native
  operation.
- `--root` other than `/` is passed to the external manager as `--root PATH`.
- **Delegation bypasses garb's security model.** The external manager's
  signatures, trust database and transaction behaviour apply; garb's signed
  index, per-file verification and rollback are not used.
- `--force` is rejected by both external backends; `--quick` is rejected by the
  `apk` backend; `--key` and `--allow-unsigned` are native-only options.
- `garb install` maps to `pacman -S --needed`: a package that is already
  installed and current is skipped instead of reinstalled. Use
  `garb upgrade PACKAGE` (or `garb install --upgrade PACKAGE`) when a reinstall
  is what you want. `grintion-desktop` deliberately omits `--needed` so a seeded
  package is reinstalled and completed.
- The image ships `/etc/pacman.conf`, the Arch public keyring, gpg helpers and a
  local package database seeded from the build host by
  `build/seed-pacman-db.py`. The seed records commands, their dependency
  closure, backend packages, every package path present in the image, and the
  complete shared-library set of each partially present package. It also
  removes unowned udev data, so a later install neither collides with a base
  file nor skips a package that is missing a library. `apk` is not included.
- pacman uses the dated Arch Linux Archive snapshot in
  `config/arch-snapshot` rather than the rolling mirrors. The image's
  `cryptsetup`, `curl`, `pacman` and `sudo` are linked against
  `libcrypto.so=3-64`/`libssl.so=3-64`; rolling Arch moved to OpenSSL 4, so a
  desktop transaction failed with `installing openssl (4.1.0-1) breaks
  dependency 'libcrypto.so=3-64'`. The snapshot contains OpenSSL 3.6.5 and
  matches the seeded base. Before a transaction, `garb`, `grintion-desktop`,
  the installer, `grintion-apps`, `grintion-kernel` and `grintion-driver-select`
  run `grintion-pacman-mirror`. It probes complete ALA endpoints and rewrites
  the three dated `Server` lines to the faster one while preserving the
  snapshot date and signatures. The primary `archive.archlinux.org` is the only
  built-in endpoint: `umea.archive.pkgbuild.com` serves `core.db` but returns
  404 for package archives under `/repos`, so it is not selectable by default.
  Operators can add complete mirrors through `GRINTION_ALA_MIRRORS`.
  `ParallelDownloads = 10` keeps large desktop transactions moving; the helper
  leaves the primary as a fallback. The image also ships `/etc/gai.conf` with
  `precedence ::ffff:0:0/96 100`, so name resolution returns IPv4 addresses
  first: the archive host accepted IPv6 connections but stalled on the paths
  measured here while IPv4 delivered the same package. IPv6 is still used when
  a host has no IPv4 address.
- `/etc/pacman.conf` sets `DisableDownloadTimeout` because the archive can move
  a large package below pacman's default low-speed cutoff. A slow but
  progressing KDE transaction therefore continues instead of aborting and
  re-downloading the missing package. `grintion-desktop` passes the equivalent
  `--disable-download-timeout` flag and still retries a failed transaction.
  Because that flag also removes pacman's bound on a transfer that stops
  sending bytes, `grintion-desktop` preflights the resolved package URL with a
  hard deadline and stops the transaction when neither the package cache nor
  the pacman log changes for five minutes. See `docs/INSTALL.md` for the
  timeout variables and the recovery command.
- Older 0.12.1 images built before the ownership fix can install Firefox once
  with `sudo pacman -S --overwrite '/usr/lib/libXss.so*' firefox`. This
  overwrite is limited to the three known libXss library paths; do not use a
  blanket `--overwrite '*'`. A rebuilt image needs no workaround, and
  `garb install firefox` delegates to pacman and retries only reported paths.
- Signatures use `SigLevel = Required DatabaseOptional`, matching Arch's own
  default: package signatures are mandatory, but the repository does not
  publish detached database signatures (`core.db.sig`/`extra.db.sig` return
  404). Requiring `DatabaseRequired` makes `pacman -Sy` fail. The Arch keyring
  is pinned by `config/pacman-keyring.sha256` at image build time. Package
  scripts and hooks may assume systemd; no Grintion-specific hook setup is
  provided.
- Repository, package-building and signing commands (`build`, `repo-build`,
  `repo-index`, `keygen`, `sign-index`) always use the native implementation.

---

## Repository configuration

```text
/etc/garb/repos.d/<name>.conf      repository definition
/etc/garb/keys/<name>.pub          trusted Ed25519 public key
/var/cache/garb/repos/<name>/      verified index and downloads
/var/lib/garb/db.json              installed package database
/var/lib/garb/tmp/                 staging and rollback backups
```

A repository definition is a small key/value file:

```ini
# /etc/garb/repos.d/local.conf
name = local
url = file:///srv/garb
```

`name` defaults to the config file stem. `url` may be `file:///path`, an
absolute path, or an HTTP(S) base URL. The client requests
`<url>/index.json` and `<url>/index.json.sig`, then verifies the signature with
`/etc/garb/keys/<name>.pub`.

There is no built-in repository and no key is trusted by default. An installed
system ships an empty `repos.d` directory.

---

## Repository layout

```text
index.json
index.json.sig
demo-hello-1.0.0-1.garb
demo-lib-1.0.0-1.garb
```

```json
{
  "schema": 1,
  "generated": 1767225600,
  "index_version": 1767225600,
  "expires": 1769817600,
  "packages": {
    "demo-hello": {
      "version": "1.0.0",
      "release": 1,
      "description": "Demo executable that depends on demo-lib",
      "license": "GPL-3.0-or-later",
      "arch": ["x86_64"],
      "dependencies": ["demo-lib"],
      "filename": "demo-hello-1.0.0-1.garb",
      "sha256": "<archive digest>",
      "size": 1234
    }
  }
}
```

An index holds **one version per package name**. A repository that needs to
serve multiple versions must use several repositories or distinct names.

The signature is Ed25519 over the exact bytes of `index.json`. `garb` verifies
it with `openssl pkeyutl -verify -rawin` before the index is parsed or trusted.
A missing key, a malformed signature, or a key mismatch is fatal.
`garb update --allow-unsigned` exists for local development only; it disables
the trust check and must not be used for a production repository.

Each index also carries a monotonic `index_version` and an `expires` Unix
timestamp. `garb update` rejects an index whose expiry has passed, and rejects an
index whose version is older than the cached one. That blocks replay of a
captured, signed index that names a vulnerable package version. Regenerate and
re-sign an expired index before publishing.

---

## Package format

A `.garb` file is a gzip-compressed tar archive containing:

```text
GARB_METADATA.json
<package files...>
```

`GARB_METADATA.json` records the schema, package identity, declared
dependencies and one entry per file:

```json
{
  "schema": 1,
  "name": "demo-hello",
  "version": "1.0.0",
  "release": 1,
  "description": "...",
  "license": "GPL-3.0-or-later",
  "arch": ["x86_64"],
  "dependencies": ["demo-lib"],
  "files": [
    {"path": "usr/bin/grintion-hello", "type": "file",
     "sha256": "<digest>", "mode": "0755"},
    {"path": "usr/lib/example", "type": "symlink", "target": "../lib/example"}
  ]
}
```

Paths are relative to the filesystem root and must not escape it. Absolute
paths, `..` components and undeclared files are rejected during installation.
Setuid and setgid modes are rejected both when a package is built and when it is
installed; privileged binaries are part of the base image's explicit
`config/rootfs.setuid` list, not of repository packages.

Archives are built deterministically: sorted entries, uid/gid 0, a fixed mtime
derived from `SOURCE_DATE_EPOCH`, and gzip mtime 0.

---

## Garbfile

A package is described by a TOML `Garbfile` and a `root/` tree that mirrors the
target filesystem:

```text
packages/demo-hello/
├── Garbfile
└── root/
    └── usr/bin/grintion-hello
```

```toml
[package]
name = "demo-hello"
version = "1.0.0"
release = 1
description = "Demo executable that depends on demo-lib"
license = "GPL-3.0-or-later"
arch = ["x86_64"]

[dependencies]
runtime = ["demo-lib"]
```

`[build]` is parsed for forward compatibility but **not executed** in 1.0; a
warning is printed and the files under `root/` are packaged as-is. There are no
pre/post-install hooks, no conflicts/provides/replaces fields, and no version
constraints in dependency lists.

---

## Building and signing a repository

```sh
# 1. Create a key pair once. Keep private.pem offline.
garb keygen keys

# 2. Build every package.
garb repo-build packages output/packages

# 3. Write and sign the index.
garb repo-index output/packages --key keys/private.pem

# 4. Publish the directory and install the public key on clients.
install -m 0644 keys/public.pem /etc/garb/keys/local.pub
```

To replace the signature on an existing index:

```sh
garb sign-index output/packages/index.json --key keys/private.pem
```

The Makefile target `make packages` performs steps 2 and 3 without a key, so the
resulting index is unsigned and useful only with `--allow-unsigned`.

---

## Install semantics

1. Resolve the requested names and runtime dependencies from the cached,
   verified indexes, including the dependencies of local `.garb` archives.
   Dependencies are installed before their dependents. An archive whose
   dependency is neither installed nor available fails before anything is
   written.
2. Download (or copy) the archive and verify its SHA-256 from the index.
3. Extract every archive in the plan into a staging directory under
   `/var/lib/garb/tmp`, rejecting absolute paths, `..` traversal and escaping
   symlinks.
4. Verify every declared file hash and mode, reject setuid/setgid files, and
   reject files that the package does not declare — for the whole plan before
   the first package is committed.
5. Refuse the transaction when a declared path is already owned by another
   installed package or by another package in the plan, unless `--force` is
   given.
6. Move each package's files into place, backing up any file or directory that
   is replaced. This commit remains per-package.
7. Write `/var/lib/garb/db.json` atomically with `os.replace`.

If any step fails, files installed so far are removed and the backup is
restored; when a restore step fails, the backup directory is kept under
`/var/lib/garb/tmp/` and its path is reported. `remove` deletes the recorded
files in reverse order, refuses to leave another installed package without a
dependency, and refuses to delete a file whose current hash differs from the
database, unless `--force` is given.

A multi-package command is staged as one plan but committed package by package.
If a commit fails after an earlier package succeeded, that earlier package stays
installed; the journal records `failed` with `partial: true`. A filesystem
snapshot is still the only single-atomic rollback for the whole root.

Generation rollback restores changed packages from a cached archive whose digest
matches the generation, or from a signed index entry with that exact digest. All
changed archives are staged and verified before the first restore commit. If the
exact archive is unavailable, rollback stops rather than leaving a database that
claims a version whose files are not present. Packages absent from the target
generation are removed after restoration; locally modified files are refused
unless `--force` is given. Configuration and user data are not package content;
use `grintion-snapshot` for those.

---

## Transaction safety and recovery

Mutating native commands (`install`, `remove`, `upgrade`) take an exclusive
`flock` on `/var/lib/garb/lock` for the duration of the transaction. A second
transaction fails immediately and prints the holder's PID and command instead of
interleaving file moves and database writes.

Every transaction is recorded in `/var/lib/garb/journal.jsonl` (mode 0600) with
a transaction ID, timestamp, target root, requested packages and one of three
states: `started`, `committed` or `failed`. A failed record also carries
`partial: true` when at least one package had already committed, and
`partial: false` when no package changed. The record is fsynced before the
command proceeds, so a crash leaves a visible `started` entry rather than a
silent half-install. The journal never contains file contents or passwords.

`garb fsck` separates errors from warnings:

- **Errors:** corrupt or structurally invalid database, duplicate file
ownership, unsafe paths, missing files or symlinks, changed symlink targets,
and (with `--hash`) modified file contents.
- **Warnings:** a dependency supplied by the base image and therefore absent
from the native database, a journal transaction with no result, and a leftover
`garb-backup-*` directory from an interrupted rollback.

`garb fsck` exits 1 only when an error is present. `--format json` emits the
full issue list for a bug report. A corrupt database is no longer replaced with
an empty one: `garb` fails closed because the database is the only record of
which files belong to which package.

`garb history` prints the last 20 records by default; `--limit 0` prints all of
them. It is an audit trail, not a rollback mechanism. `garb rollback-generation`
restores package content, but it is not a filesystem snapshot and does not
restore configuration or user data. Use `grintion-snapshot` for a whole-root
rollback.

---

## Limits

- No source builds, build scripts or maintainer scripts.
- No sandbox: installation runs as root and writes directly to the target root.
- No per-package signature. Trust is anchored in the repository index key.
- Delta updates, version pinning, holds and downgrades are native-backend features; external pacman/apk backends do not implement them.
- Content rollback needs the exact archive bytes recorded in the target
  generation. The repository cache keeps replaced archives under
  `.archive-history/<sha256>/`; `garb clean` removes them. Without a cached
  archive or a signed index naming the same digest, rollback refuses instead of
  restoring a different build. A snapshot is the only whole-root rollback.
- Indexes expire (30 days by default) and are refused after replay. A repository
  must be re-indexed and re-signed before the expiry window closes.
- No automatic updates or background service.
- No hosted repository. `make packages` creates a local unsigned demo
  repository; signing and hosting are operator responsibilities.
- Delegated pacman transactions inherit pacman's own prompts. `garb` passes
  `--noconfirm`, but a provider replacement or file-conflict question can still
  abort a desktop install when Arch changes package relationships. This was
  observed during the 0.8.4 desktop probe and recovered by re-running the
  transaction; `garb` did not change pacman's resolution behaviour.
- Repository metadata is trusted for package names and dependencies; a
  compromised signing key compromises every client that trusts it.
