# Installing Grintion-OS

Grintion-OS 0.24.1 installs from the live ISO to a target disk or existing
partitions. The installer supports automatic whole-disk partitioning or custom
pre-existing partitions (`--custom`), multi-filesystem roots (ext4, Btrfs, XFS,
F2FS), LUKS2 encryption for root and `/home`, swap partitions and root swapfiles,
dual-boot Limine chainloading, disk secure erase, removable/USB installs,
preservation of home data across reinstalls, and an interactive guided TUI
wizard (`--tui`).

If you want to try the system without touching a disk, boot the ISO and stop at
the live shell. Nothing is written to storage in that mode.

---

## 1. Write the ISO to removable media

```sh
sudo dd if=output/grintion-os-x86_64.iso of=/dev/sdX bs=4M status=progress conv=fsync
sync
```

Replace `/dev/sdX` with the whole device, not a partition. The image is hybrid
and boots on BIOS and UEFI systems. Secure Boot must be disabled in firmware to boot
the live installation media, as the live Limine bootloader does not carry a Microsoft-signed
shim. (After installation, user-owned Secure Boot can be enabled via MOK enrollment; see
[docs/SECURE-BOOT.md](SECURE-BOOT.md)).

## 2. Boot the live environment

The boot menu offers two entries:

- **Grintion-OS 0.24.1 (live, RAM)** - normal live boot.
- **Grintion-OS 0.24.1 (recovery shell)** - drops to `/bin/sh` before runit.

The live session logs in as `root` with no password. This is intentional for a
live medium: anyone with console access has root. Do not expose a live system to
untrusted people.

The root filesystem is an overlay: the initramfs is the read-only lower layer
and a tmpfs is the upper layer. Reboots discard all changes unless persistence
is configured (see below).

Do not install a full KDE Plasma set directly into the live RAM overlay. KDE's
download plus installed files need roughly 4.8 GiB, while the default overlay
is half of RAM (about 1.9 GiB on a 4 GiB machine). Use the installer's desktop
pre-install instead, which puts both the package cache and the installed files
on the target disk:

```sh
grintion-install --disk /dev/vda --desktop kde
```

Alternatively, boot with persistence and install KDE from that writable
partition.

The installer checks the package URL pacman will use before the desktop
transaction starts, and warns when that probe URL does not answer within 30
seconds, then lets pacman try anyway so the real error is reported instead of a
guessed network fault. The transaction then
uses the Grintion progress renderer rather than pacman's `::` output: it shows
the queue size, an ASCII progress bar, downloaded bytes, transfer rate, ETA,
package percentage and the active package. If the package cache and the pacman
log both stop changing for five minutes, the stalled pacman process is stopped.
Downloads already in the cache are kept, the installer reports the desktop as
`NOT installed`, and the base system is still installed and bootable. A slow but
progressing transfer is not interrupted. The full pacman transcript is written
to `/var/log/grintion-desktop.log` for diagnosis.

| Variable | Default | Meaning |
| --- | --- | --- |
| `GRINTION_MIRROR_CONNECT_TIMEOUT` | `10` | Seconds allowed to open the preflight connection |
| `GRINTION_MIRROR_CHECK_TIMEOUT` | `30` | Total seconds allowed for the preflight package request |
| `GRINTION_DOWNLOAD_STALL_SECONDS` | `300` | No-progress time before pacman is stopped |
| `GRINTION_LOCK_WAIT_SECONDS` | `120` | Seconds to wait for a package transaction that holds this root's lock |

The installer and `grintion-desktop` provision service accounts in the target's
`/etc/passwd`, `/etc/group`, `/etc/shadow` and `/etc/gshadow`, not in the host's
NSS databases. Desktop profiles are parsed as `KEY=VALUE` data; they are not
sourced as shell code when `--root` points at another filesystem.

If the Arch Linux Archive host is the problem, point the image at a complete
mirror that serves the pinned `/repos/<snapshot>` tree before running either
command:

```sh
GRINTION_ALA_MIRRORS=https://mirror.example.org/archlinux \
    grintion-install --disk /dev/vda --desktop kde
```

Check that the live system came up correctly:

```sh
uname -r                 # 6.12.114-grintion
ip addr show             # DHCP lease on the wired interface
sv status /var/service/* # every service should be "run"
```

### Serial console

A serial console is opt-in on installed systems. Pass `--serial` to add
`console=ttyS0,115200` beside `console=tty0` and `grintion.serial=1` to both
Limine entries; that token is what makes `/etc/sv/agetty-ttyS0/run` start a
getty. Without `--serial`, installed entries contain only `console=tty0` and
no serial login is exposed. The getty uses the normal `login(1)` PAM stack, so
it does not bypass authentication. The live ISO keeps its serial getty for
automated boot and installer tests regardless of the installed setting.

## 3. Install

List candidate disks:

```sh
lsblk -d -o NAME,SIZE,MODEL,TYPE
```

Run the installer interactively:

```sh
grintion-install --disk /dev/vda
```

After the explicit erase confirmation, it prints a target summary and works
through eight numbered phases:

1. prepare the target disk (GPT, 512 MiB FAT32 ESP, optional secure erase);
2. create the selected root filesystem (ext4, Btrfs, XFS or F2FS, optionally
   inside LUKS2);
3. mount the new root;
4. copy the live filesystem with `rsync`, shown with an elapsed-time spinner
   (rsync's output is kept and shown only on failure);
5. configure the user (added to `wheel`, with `/etc/skel`), `/etc/fstab`,
   `/etc/hostname`, the machine ID and the initramfs;
6. install Limine for BIOS or UEFI, whichever the live system booted with;
7. select firmware, CPU microcode and kernel flavor for this hardware;
8. run the post-install self-test, then unmount everything, including on
   failure, and print the elapsed install time.

### Unattended

```sh
printf '%s\n' 'change-me' | grintion-install --unattended --disk /dev/vda \
    --hostname box --user grintion --password-stdin
```

`--unattended` refuses to run without `--disk`, `--user` and a password source:
`--password-stdin` or `GRINTION_USER_PASSWORD`. Passwords are deliberately not
accepted as command-line arguments because they are visible in the process list
and shell history. Add `--root-password-stdin` (or `GRINTION_ROOT_PASSWORD`) to
unlock root; otherwise root stays locked and administration goes through
`sudo`.

### Guided TUI Wizard

Launch the interactive guided terminal UI installer:

```sh
grintion-install --tui
```

The wizard walks through eight prompts:
1. Partitioning mode (whole-disk automatic or custom pre-existing partitions)
2. Root filesystem (`ext4`, `btrfs`, `xfs`, `f2fs`)
3. Encryption (root LUKS2 and optional dedicated encrypted `/home`)
4. Swap configuration (swap partition or root swapfile)
5. Desktop environment selection (`none`, `xfce`, `kde`, `sway`, `lxqt`, `i3`)
6. Kernel flavor (`lts`, `hwe`, `dkms`)
7. Hostname
8. Administrative username

The wizard does not prompt for recovery, separate-home, security-profile or a
confirmation screen; use the corresponding command-line flags for those.

### Custom Partitioning

To install Grintion-OS into existing partitions without repartitioning the entire disk:

```sh
grintion-install --custom --root-part /dev/vda2 --esp-part /dev/vda1 \
    --swap-part /dev/vda3 --home-part /dev/vda4 \
    --hostname box --user grintion
```

### Encrypted and Multi-Filesystem Installs

```sh
printf '%s\n' 'user-secret' 'luks-secret' | grintion-install --unattended \
    --disk /dev/vda --hostname box --user grintion \
    --password-stdin --encrypt --passphrase-stdin \
    --filesystem btrfs --separate-home --swap-size 2048
```

Supported root filesystems:
- `btrfs`: Subvolume layout (`@`, `@snapshots`, optional `@home`). Default for rollback snapshots.
- `ext4`: Mature journaling filesystem.
- `xfs`: High performance and scalability.
- `f2fs`: Flash-friendly filesystem for solid-state storage.

For dedicated `/home` on non-Btrfs filesystems:
```sh
grintion-install --disk /dev/vda --home-size 20480 --encrypt-home ...
```
With `--encrypt-home`, the new home partition is formatted with LUKS2 and unlocked automatically at boot using a secure keyfile stored on the encrypted root filesystem (`/etc/grintion/home.key`). `--encrypt-home` requires a separate home partition and is rejected on Btrfs, where `@home` shares the pool.

To reuse an existing `/home` partition without reformatting it:
```sh
grintion-install --custom --root-part /dev/vda2 --esp-part /dev/vda1 \
    --home-part /dev/vda4 --keep-home ...
```
`--keep-home` requires an explicit existing home partition. It cannot be combined with `--encrypt-home`: formatting the existing partition as LUKS2 would destroy the contents that `--keep-home` promises to preserve.

### Swap Partition vs Swap File

- **Swap partition:** `--swap-size 2048` allocates a dedicated partition. With `--encrypt`, it is encrypted via `/etc/sv/cryptswap`.
- **Swap file on root:** `--swap-file 2048` allocates a swap file directly on the root filesystem. On Btrfs roots, the installer automatically applies `nodatacow` (`chattr +C`) to guarantee safe swap operations.

### Dual-Boot Detection

During installation, `grintion-install` probes the target ESP and every other FAT ESP for Windows Boot Manager and standard Linux EFI loaders (`grubx64.efi`, `systemd-bootx64.efi`, `shimx64.efi`). Each match gets an `efi_chainload` entry in `/boot/efi/limine.conf`; Windows is chainloaded through `bootmgfw.efi`. Firmware boot entries for other systems are left untouched.

### Removable / USB Install

To install to an external USB flash drive or portable hard drive:

```sh
grintion-install --disk /dev/sdb --removable ...
```

In removable mode, the installer deploys the UEFI fallback loader (`EFI/BOOT/BOOTX64.EFI`) directly to the EFI partition without invoking `efibootmgr` or modifying the host computer's NVRAM variables.

### Recovery boot entry

The installer does not reserve a separate recovery partition. Both normal
Limine entries are installed on the main ESP, and the `(recovery)` entry adds
`single grintion.recovery=1` to the kernel command line. The installed
initramfs opens a rescue shell when that marked entry fails to boot; for
offline repair, boot the live ISO and use `grintion-chroot`.

### Dry-run and Answer Files

A plan can be inspected without touching the disk or supplying secrets:

```sh
grintion-install --dry-run --json --disk /dev/vda --hostname box \
    --user grintion --encrypt --filesystem btrfs --separate-home
```

The output conforms to schema 2, including partition geometries, mountpoints, encryption modes, and dual-boot chainload plans. Answer files can be saved and supplied with `--config <file>`.

Useful flags:

| Flag | Effect |
| --- | --- |
| `--tui`, `--interactive` | Launch the interactive guided TUI installation wizard. |
| `--custom` | Custom partition mode (requires `--root-part` and `--esp-part`). |
| `--root-part DEV` | Target root partition for custom installation. |
| `--esp-part DEV` | Target EFI system partition for custom installation. |
| `--swap-part DEV` | Target swap partition for custom installation. |
| `--home-part DEV` | Target `/home` partition for custom installation. |
| `--home-size MIB` | Allocate a separate `/home` partition (whole-disk mode, ext4/xfs/f2fs; rejected on Btrfs). |
| `--encrypt-home` | Encrypt a new separate `/home` partition with LUKS2 keyfile at `/etc/grintion/home.key`. Requires a separate home partition; cannot be combined with `--keep-home`. |
| `--keep-home` | Preserve an existing separate home partition supplied with `--custom --home-part DEVICE`; no reformat. |
| `--swap-size MIB` | Add a swap partition at the end of the disk. Encrypted when `--encrypt` is set. |
| `--swap-file MIB` | Create a swap file on the root filesystem (nodatacow on Btrfs). |
| `--encrypt` | Encrypt the root partition with LUKS2 (aes-xts-plain64, argon2id). |
| `--passphrase-stdin` | Read the LUKS passphrase from standard input. |
| `--filesystem FS` | Choose root filesystem: `btrfs`, `ext4`, `xfs`, or `f2fs`. |
| `--separate-home` | Put `/home` on Btrfs `@home` subvolume (requires `--filesystem btrfs`). |
| `--secure-erase` | Securely erase the target disk with `blkdiscard` or zero-fill prior to partitioning. |
| `--removable`, `--usb` | Install in removable/USB mode without updating UEFI NVRAM entries. |
| `--desktop ENV` | Pre-install a desktop environment (`xfce`, `kde`, `sway`, `lxqt`, `i3`). GNOME is rejected because it requires systemd. |
| `--kernel FLAVOR` | Kernel flavor: `lts` (default source-built 6.12), `hwe` (Arch current kernel + headers), or `dkms` (HWE + matching headers + DKMS). |
| `--dry-run` | Validate arguments, tools and the disk, then emit plan and exit. |
| `--json` | With `--dry-run`, print the partition plan as JSON (schema 2). |
| `--config FILE` | Read a JSON answer file. Command-line flags override its values. |
| `--root-password-stdin` | Read a root password from standard input. |
| `--skip-smart` | Skip the SMART health preflight. |
| `--skip-self-test` | Skip `grintion-verify-install` after copying. |
| `--serial` | Opt in to a `ttyS0` console, serial kernel logging and LUKS prompt. |
| `--no-bootloader` | Skip Limine installation for custom bootloader management. |
| `--force` | Allow running from a system that is not the live image. |

### Kernel flavors

`lts` is the source-built 6.12 kernel and is always installed; it is the only
flavor with boot evidence in this tree. `hwe` and `dkms` download Arch's current
kernel and matching headers from the pinned snapshot, build a
Grintion-specific initramfs with `mkinitcpio`, and add a separate Limine entry.
The LTS entry is retained, so a HWE problem is recoverable from the boot menu.
HWE/DKMS need network access during installation and significantly more disk
space; they are not a replacement for the hardened LTS kernel. On an installed
system, use:

```sh
sudo grintion-kernel flavors
sudo grintion-kernel install hwe
sudo grintion-kernel install dkms
sudo grintion-kernel list
```

`dkms` also installs the compiler and module-build dependencies pulled in by
the `dkms` package. Out-of-tree modules still need signing for this kernel's
`CONFIG_MODULE_SIG_FORCE=y`; use `grintion-module-sign` after building them.

### After installation

Remove the installation medium and reboot. Log in as the user you created. Root
is locked by default, so administrative work goes through `sudo`.

If you chose `--desktop none`, the console is the intended base system. Add a
desktop later with `sudo grintion-desktop install kde` (or `xfce`, `lxqt`,
`sway`, `i3`); nothing needs to be reinstalled.

```sh
sudo passwd root          # only if you want a root password
date                      # UTC by default
# The full timezone database is installed, so this works for any Region/City.
ln -sf /usr/share/zoneinfo/Region/City /etc/localtime
```

### Installing additional packages

The image includes **pacman** as an external backend for `garb`; `apk` is not
installed. Run package operations as root. pacman's operation letters are
uppercase (`-S`, not `-s`); on Grintion use `garb`:

```sh
sudo garb install firefox networkmanager plasma-meta
sudo garb update
```

Fresh images ship the pinned Arch sync databases, so both `sudo pacman -S
firefox` and `sudo garb install firefox` resolve packages without a separate
`pacman -Sy`. If the databases are missing from a custom root, `garb` repairs
them automatically before delegating. `garb` also accepts the names people
commonly use from other distributions: `NetworkManager` becomes `networkmanager`,
`kde-plasma` becomes `plasma-meta`, `alsamixer` becomes `alsa-utils`, and `nvim`
becomes `neovim`. Direct pacman still needs the Arch package name, so use
`sudo pacman -S alsa-utils` there.

The databases come from the dated Arch Linux Archive snapshot in
`config/arch-snapshot`. Keeping that date matched to the image matters: the
base's `cryptsetup`, `curl`, `pacman` and `sudo` are linked against OpenSSL 3,
while rolling mirrors have moved to OpenSSL 4 and return
`breaks dependency 'libcrypto.so=3-64'`. `garb install` delegates to
`pacman -S --needed --noconfirm`. The native signed-repository backend is still
available with `garb --backend native`; it does not use pacman.

Grintion-OS is not Arch: there is no `pacstrap` on an installed system, and an
Arch installation guide does not apply here. Install from the live image with
`grintion-install`, and add software with `garb`:

```sh
sudo garb install jq
sudo grintion-desktop install kde
```

`garb list` and `garb clean` operate on the native signed-repository database
and cache; use `pacman -Q` / `pacman -Sc` for pacman-installed packages.

---

## Graphical Desktop Environments

Grintion-OS boots into a lightweight console prompt for administrative efficiency. Graphical desktop environments can be installed from this console. XFCE, i3, KDE Plasma (Wayland/SDDM), LXQt (LightDM/X11) and Sway are verified in QEMU/KVM (see [VERIFICATION.md](VERIFICATION.md)). GNOME is not supported: `gnome-session` requires the systemd user session manager, and the installer refuses that profile before downloading packages.

### Pre-installing during disk installation

```sh
grintion-install --disk /dev/vda --user myuser --desktop xfce
```

### Installing on an active system

```sh
grintion-desktop list               # List supported environments
sudo grintion-desktop install xfce   # Install XFCE desktop & LightDM
sudo grintion-desktop install kde    # Install KDE Plasma & SDDM
sudo grintion-desktop install lxqt   # Install LXQt & LightDM
sudo grintion-desktop install sway   # Install Sway Wayland tiling WM
sudo grintion-desktop drivers        # Auto-detect GPU and install drivers
```

See [docs/DESKTOP-GUI.md](DESKTOP-GUI.md) for detailed configuration, display manager supervision with runit, and hardware acceleration guides.

---

## Persistent live storage

Persistence keeps changes to the live root across reboots. The default format
is a LUKS2 container whose label is `GRINTION_PERSIST`; the live init asks for
the passphrase, opens it, and uses `upper/` and `work/` inside the inner ext4
filesystem as the overlay upper layer. Existing plain-ext4 persistence is still
recognised, and `--no-encrypt` creates it for compatibility.

1. Boot the live image.
2. Create a partition on the live USB. It can be any size; 4 GiB is a practical
   minimum, and it must not overlap the ISO9660 data.
3. Format it:

   ```sh
   grintion-persist
   ```

   The tool lists block devices, asks for a partition, requires you to type
   `YES`, creates a LUKS2 container (AES-XTS-512, Argon2id), formats the inner
   ext4 filesystem and creates the overlay directories. The passphrase is read
   through stdin, never as an argument. For unattended creation:

   ```sh
   printf 'change-me\n' | grintion-persist --passphrase-stdin -y /dev/sdX3
   ```

   Use `--no-encrypt` only for compatibility; it writes the overlay upper layer
   to plain ext4.

4. Reboot. The live init prints `persistence device ... is LUKS2-encrypted`,
   asks `Enter persistence passphrase:`, and then reports
   `encrypted persistence unlocked`.

Things to know:

- The persistence partition stores the **entire** upper layer, including
  passwords, SSH keys and package state. It is encrypted by default with a
  passphrase that is never stored on disk. Losing the passphrase loses the
  overlay.
- Three failed unlock attempts fall back to a RAM overlay; the live init never
  mounts ciphertext as plain ext4 and never silently writes to an unencrypted
  partition.
- The live init mounts persistence `nosuid,nodev` so it cannot inject setuid
  binaries or device nodes.
- A full partition makes the overlay fail; the live init falls back to RAM only
  if the mount itself fails, not when the filesystem fills later.
- To reset persistence, reformat the partition or delete `upper/` and `work/`
  while it is unmounted.
- The installer does **not** create a persistence partition and installed
  systems do not use one.

---

## Networking

The `network` service reads `/etc/grintion/network.conf`. With no explicit
`[interface ...]` sections it runs DHCP on every detected wired interface.
Configure static addressing with:

```sh
grintion-network set-static enp0s3 192.168.1.50/24 192.168.1.1 1.1.1.1,8.8.8.8
```

`grintion-network status` shows the configuration, current addresses and service
state. `grintion-network apply` restarts the supervised services after manual
configuration edits.

### Wi-Fi

`grintion-network connect` writes the `[wifi]` section, enables the supervised
`wpa_supplicant` service and restarts networking:

```sh
grintion-network connect "SSID"
grintion-network connect "SSID" "passphrase"   # non-interactive
grintion-network status
grintion-network disconnect
```

The passphrase is stored in `/etc/grintion/network.conf` with mode `0600`; the
generated `wpa_supplicant.conf` is also `0600`. A 64-hex PSK is accepted without
quotes. `grintion-network wifi-scan` lists visible SSIDs.

The manual tools (`iw`, `wpa_supplicant`, `wpa_cli`, `rfkill`) remain available
for debugging, but the supervised service is the supported path.

---

## Troubleshooting

**The installer refuses the disk.** It requires a block device, at least 4 GiB
of space, and no mounted partitions. Unmount anything auto-mounted by the live
session and retry.

**The installed system drops to a recovery shell.** The message names the
failing step: root argument, LUKS unlock, filesystem check or mount. Check that
the disk is attached and that the firmware boot order points at it. For an
encrypted install, the prompt is on the last console listed on the kernel
command line; use `--serial` if the display is not available. See
[RECOVERY.md](RECOVERY.md) for snapshot, boot-health and self-test commands.

**UEFI boot does not appear.** Confirm the firmware is in UEFI mode (not CSM),
Secure Boot is off, and the ESP contains `EFI/BOOT/BOOTX64.EFI`. The installer
installs Limine to the removable-media path, so no NVRAM entry is required.

**No network after install.** Check `grintion-network status`, then
`sv status /var/service/network` and `cat /var/log/dhcpcd.log`. The service
honours `/etc/grintion/network.conf`; with no interface sections it runs DHCP on
every detected wired interface. Virtio and e1000 NICs are supported by the
kernel configuration.

**Virtual Machine Requirements (VirtualBox / QEMU / VMware):**
- **RAM:** Minimum **2048 MB (2 GB)** recommended for the live environment. Because Grintion-OS runs from a high-speed memory overlay (unpacking the live root filesystem into RAM), virtual machines configured with under 1024 MB RAM will encounter an out-of-memory error during initramfs decompression (`Initramfs unpacking failed: write error`).
- **CPUs:** 2 vCPUs recommended.
- **Graphics Controller:** VMSVGA (VirtualBox) or VirtIO GPU (QEMU).

**Serial console.** Installed entries use `console=tty0` only. With `--serial`
they add `console=ttyS0,115200` and `grintion.serial=1`, keeping the display as
the primary console while mirroring kernel output and enabling a serial getty.
The live image always provides a serial console for automated tests.
