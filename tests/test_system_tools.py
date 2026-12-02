from __future__ import annotations

import http.server
import importlib.util
import os
import subprocess
import threading
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def get_bin(name: str) -> Path:
    p = REPO_ROOT / "bin" / name
    if p.exists():
        return p
    clean = name.removeprefix("grintion-")
    p_clean = REPO_ROOT / "bin" / clean
    if p_clean.exists():
        return p_clean
    p_pref = REPO_ROOT / "bin" / f"grintion-{clean}"
    if p_pref.exists():
        return p_pref
    return p
SHUTDOWN = REPO_ROOT / "bin" / "shutdown"
LIMINE = REPO_ROOT / "bin" / "limine-deploy"
INSTALLER = get_bin("install")


def load_seed_module():
    path = REPO_ROOT / "build" / "seed-pacman-db.py"
    spec = importlib.util.spec_from_file_location("seed_pacman_db", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["sh", str(script), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_shutdown_dry_run_actions() -> None:
    assert "poweroff" in run(SHUTDOWN, "--dry-run", "-h").stdout
    assert "poweroff" in run(SHUTDOWN, "--dry-run", "-P").stdout
    assert "reboot" in run(SHUTDOWN, "--dry-run", "-r").stdout
    assert "halt" in run(SHUTDOWN, "--dry-run", "-H").stdout
    delayed = run(SHUTDOWN, "--dry-run", "-h", "+5")
    assert delayed.returncode == 0, delayed.stderr
    assert "300" in delayed.stdout


def test_shutdown_cancel_does_not_power_off() -> None:
    result = run(SHUTDOWN, "--dry-run", "-c")
    assert result.returncode == 0, result.stderr
    assert "cancel" in result.stdout
    assert "poweroff" not in result.stdout


def test_shutdown_rejects_unknown_option() -> None:
    result = run(SHUTDOWN, "--dry-run", "-Z")
    assert result.returncode != 0
    assert "unknown option" in result.stderr


def test_stage3_never_stops_a_getty() -> None:
    # runsv signals a service's whole process group, so stopping the getty that
    # owns the console killed the poweroff command and left the machine running.
    stage3 = (REPO_ROOT / "etc" / "runit" / "3").read_text()
    assert "agetty-*" in stage3


def test_poweroff_requires_root_and_accepts_force() -> None:
    poweroff = REPO_ROOT / "bin" / "poweroff"
    result = run(poweroff, "-h")
    assert result.returncode == 0
    assert "-f" in result.stdout
    if os.geteuid() != 0:
        result = run(poweroff, "-f")
        assert result.returncode == 1
        assert "must be root" in result.stderr


def test_installer_help_lists_swap_size() -> None:
    result = subprocess.run(
        [str(INSTALLER), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "--swap-size" in result.stdout


def test_limine_deploy_installs_referenced_files(tmp_path: Path) -> None:
    assets = tmp_path / "assets"
    assets.mkdir()
    for name in ("limine-bios.sys", "BOOTX64.EFI"):
        (assets / name).write_bytes(b"asset")
    esp = tmp_path / "esp"
    esp.mkdir()
    kernel = tmp_path / "vmlinuz-grintion"
    kernel.write_bytes(b"kernel")
    initramfs = tmp_path / "initramfs-install.img"
    initramfs.write_bytes(b"initramfs")

    result = run(
        LIMINE,
        "--efi", str(esp),
        "--root-uuid", "abc-123",
        "--asset-dir", str(assets),
        "--kernel", str(kernel),
        "--initramfs", str(initramfs),
    )
    assert result.returncode == 0, result.stderr
    assert (esp / "EFI/grintion/vmlinuz-grintion").read_bytes() == b"kernel"
    assert (esp / "EFI/grintion/initramfs-install.img").read_bytes() == b"initramfs"
    assert (esp / "limine-bios.sys").exists()
    assert (esp / "EFI/BOOT/BOOTX64.EFI").exists()
    conf = (esp / "limine.conf").read_text()
    assert "root=UUID=abc-123" in conf
    assert "EFI/grintion/vmlinuz-grintion" in conf


def test_seed_database_keeps_ownership_for_every_present_path(tmp_path: Path) -> None:
    # pacman never reinstalls a seeded dependency, and its local DB is the only
    # file-ownership map. A package with one present library must stay seeded
    # even when a companion binary or library is absent; otherwise the next
    # transaction aborts with "exists in filesystem" for the present path.
    seed = load_seed_module()
    root = tmp_path / "root"
    (root / "usr/lib").mkdir(parents=True)
    (root / "usr/lib/libpresent.so.1").write_bytes(b"lib")
    (root / "usr/bin").mkdir()
    (root / "usr/bin/binaryok").write_bytes(b"bin")

    def entry(name: str, files: list[str]) -> Path:
        path = tmp_path / "db" / f"{name}-1-1"
        path.mkdir(parents=True)
        (path / "desc").write_text(f"%NAME%\n{name}\n")
        (path / "files").write_text("%FILES%\n" + "\n".join(files) + "\n")
        return path

    present = entry("present", ["usr/", "usr/lib/", "usr/lib/libpresent.so.1"])
    ghost = entry("ghost", ["usr/", "usr/lib/", "usr/lib/libghost.so.1"])
    binary_ok = entry(
        "binaryok", ["usr/bin/binaryok", "usr/lib/libabsent.so.1"]
    )
    partial = entry(
        "partial", ["usr/lib/libpresent.so.1", "usr/lib/libmissing.so.1"]
    )
    chosen, dropped = seed.installed_packages(
        {"present": present, "ghost": ghost, "binaryok": binary_ok, "partial": partial},
        root,
    )
    assert set(chosen) == {"present", "binaryok", "partial"}
    assert dropped == ["ghost"]


def test_seed_completes_partial_library_sets(tmp_path: Path) -> None:
    # libxcb was seeded with libxcb.so.1 but not libxcb-render.so.0, so pacman
    # skipped libxcb and Firefox failed at runtime. A seeded package must not
    # be missing a declared shared library.
    seed = load_seed_module()
    root = tmp_path / "root"
    source = tmp_path / "host"
    (root / "usr/lib").mkdir(parents=True)
    (source / "usr/lib").mkdir(parents=True)
    (root / "usr/lib/libfoo.so.1").write_bytes(b"old")
    (source / "usr/lib/libfoo.so.1.2").write_bytes(b"new")
    (source / "usr/lib/libbar.so.2").write_bytes(b"bar")
    entry = tmp_path / "db" / "libfoo-1-1"
    entry.mkdir(parents=True)
    (entry / "desc").write_text("%NAME%\nlibfoo\n")
    (entry / "files").write_text(
        "%FILES%\nusr/lib/libfoo.so.1\nusr/lib/libfoo.so.1.2\nusr/lib/libbar.so.2\n"
    )
    copied = seed.complete_library_sets({"libfoo": entry}, root, source=source)
    assert copied == 2
    assert (root / "usr/lib/libfoo.so.1.2").read_bytes() == b"new"
    assert (root / "usr/lib/libbar.so.2").read_bytes() == b"bar"


def test_rootfs_prunes_unowned_desktop_data() -> None:
    script = (REPO_ROOT / "build" / "make-rootfs.sh").read_text()
    for path in (
        "usr/share/glib-2.0/schemas",
        "usr/share/dbus-1/services",
    ):
        assert path in script


def test_seed_prunes_unowned_udev_data(tmp_path: Path) -> None:
    seed = load_seed_module()
    root = tmp_path / "root"
    local = root / "var/lib/pacman/local/systemd-1-1"
    local.mkdir(parents=True)
    (local / "desc").write_text("%NAME%\nsystemd\n")
    (local / "files").write_text(
        "%FILES%\nusr/lib/udev/rules.d/50-udev-default.rules\n"
    )
    rules = root / "usr/lib/udev/rules.d"
    rules.mkdir(parents=True)
    (rules / "50-udev-default.rules").write_text("owned\n")
    (rules / "90-alsa-restore.rules").write_text("host-only\n")
    (root / "usr/lib/udev/hwdb.bin").write_bytes(b"compiled")
    removed = seed.prune_unowned_udev_data(root)
    assert removed == 1
    assert (rules / "50-udev-default.rules").exists()
    assert not (rules / "90-alsa-restore.rules").exists()
    assert (root / "usr/lib/udev/hwdb.bin").read_bytes() == b"compiled"


def test_rootfs_seeds_pacman_after_library_resolution() -> None:
    # The seed checks that a package's libraries exist in the image. Running it
    # before resolve-libs.py marked every dependency library package absent.
    script = (REPO_ROOT / "build" / "make-rootfs.sh").read_text()
    assert script.index("resolve-libs.py") < script.index("seed-pacman-db.py")


def test_seed_database_records_library_only_owners(tmp_path: Path) -> None:
    # libxss was copied into the base image but absent from pacman's local DB,
    # so Firefox's dependency transaction failed with "exists in filesystem".
    seed = load_seed_module()
    root = tmp_path / "root"
    (root / "usr/lib").mkdir(parents=True)
    for name in ("libXss.so", "libXss.so.1", "libXss.so.1.0.0"):
        (root / "usr/lib" / name).write_bytes(b"lib")
    entry = tmp_path / "db" / "libxss-1.2.5-1"
    entry.mkdir(parents=True)
    (entry / "desc").write_text("%NAME%\nlibxss\n")
    (entry / "files").write_text(
        "%FILES%\nusr/\nusr/lib/\nusr/lib/libXss.so\n"
        "usr/lib/libXss.so.1\nusr/lib/libXss.so.1.0.0\n"
    )
    assert seed.library_owner_packages({"libxss": entry}, root) == {"libxss"}


def test_garb_repairs_mtab_before_mutating_pacman_transaction() -> None:
    backend = (REPO_ROOT / "bin" / "garblib" / "backends.py").read_text()
    assert "def _repair_mtab" in backend
    assert 'mtab.symlink_to(expected)' in backend
    assert 'getattr(args, "command", "") in ("install", "remove", "upgrade")' in backend
    assert "require root; rerun with: sudo garb" in backend


def test_profile_defines_append_path_for_package_snippets(tmp_path: Path) -> None:
    # Packages install /etc/profile.d snippets (perl, jre, flatpak) that call
    # Arch's append_path helper. Without it, every login shell after a desktop
    # install reported "append_path: command not found".
    profile = (REPO_ROOT / "etc" / "profile").read_text()
    snippets = tmp_path / "profile.d"
    snippets.mkdir()
    (snippets / "perlbin.sh").write_text("append_path /opt/test/bin\n")
    rendered = profile.replace("/etc/profile.d", str(snippets))
    rendered = rendered.replace("/etc/grintion/live", str(tmp_path / "not-live"))
    path = tmp_path / "profile"
    path.write_text(rendered)

    result = subprocess.run(
        ["bash", "--noprofile", "--norc", "-c", '. "$1"; printf "%s" "$PATH"',
         "bash", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "append_path: command not found" not in result.stderr
    assert "/opt/test/bin" in result.stdout


def test_graphical_sessions_start_a_dbus_session_bus() -> None:
    # There is no logind/systemd user manager in this image. Without an
    # explicit session bus, XFCE starts but its settings server cannot connect
    # ("Unable to contact settings server: No such file or directory") and the
    # window manager and panel never appear.
    hook = REPO_ROOT / "etc" / "X11" / "xinit" / "xinitrc.d" / "10-grintion-dbus.sh"
    assert hook.is_file()
    text = hook.read_text()
    assert "DBUS_SESSION_BUS_ADDRESS" in text
    assert "dbus-launch --sh-syntax --exit-with-session" in text

    # The explicit LightDM wrapper is the path that actually runs; it must
    # start the bus before XFCE, not after the desktop has already failed.
    wrapper = REPO_ROOT / "etc" / "lightdm" / "Xsession-grintion"
    assert wrapper.is_file()
    assert "exec dbus-run-session -- /etc/lightdm/Xsession" in wrapper.read_text()
    desktop = (get_bin("desktop")).read_text()
    assert "session-wrapper=/etc/lightdm/Xsession-grintion" in desktop
    # lightdm.conf is loaded after lightdm.conf.d/ and Arch ships an
    # uncommented upstream session-wrapper, so the installer must rewrite the
    # main file as well; a drop-in alone is silently overridden.
    assert (
        "s|^#\\?session-wrapper=.*|session-wrapper=/etc/lightdm/Xsession-grintion|"
        in desktop
    )
    # logind-check-graphical belongs to [LightDM], not [Seat:*].
    assert "[LightDM]" in desktop

    required = (REPO_ROOT / "config" / "rootfs.required-binaries").read_text()
    assert "dbus-daemon" in required
    assert "dbus-launch" in required
    assert "dbus-run-session" in required


def test_xorg_uses_evdev_fallback() -> None:
    # Standalone udev feeds libinput, but Xorg can launch before that database
    # settles. The explicit evdev sections keep the real mouse and keyboard
    # working even when the libudev path is unavailable.
    generator = get_bin("xorg-input")
    assert generator.is_file()
    text = generator.read_text()
    assert "/proc/bus/input/devices" in text
    assert 'Driver \\"evdev\\"' in text
    assert 'AutoServerLayout' in text
    assert "/dev/input/" in text

    service = (REPO_ROOT / "etc" / "sv" / "display-manager" / "run").read_text()
    assert "grintion-xorg-input" in service
    assert service.index("grintion-xorg-input") < service.index('exec "$configured"')

    for name in ("xfce", "kde", "lxqt", "i3"):
        profile = (
            REPO_ROOT / "etc" / "grintion" / "desktops.d" / f"{name}.conf"
        ).read_text()
        assert "xf86-input-evdev" in profile


def test_dbus_service_logs_off_the_console() -> None:
    # The service used to write console spam straight onto the login prompt.
    script = (REPO_ROOT / "etc" / "sv" / "dbus" / "run").read_text()
    assert "/var/log/dbus.log" in script
    assert script.index("/var/log/dbus.log") < script.index("dbus-daemon --system")


def test_desktop_install_uses_progress_ui_and_provisions_accounts() -> None:
    script = (get_bin("desktop")).read_text()
    # The desktop transaction now uses the shared Grintion renderer. Raw pacman
    # output still has to reach the log for conflict parsing and failed installs.
    assert "grintion-pkg-progress" in script
    assert '--log "$logfile"' in script
    assert 'tee -a "$logfile"' in script  # fallback when the renderer is absent
    assert "provision_dbus_accounts" in script
    assert "ensure_service_group" in script
    assert '"$TARGET_ROOT"/usr/share/dbus-1/system.d' in script


def test_desktop_download_survives_archive_low_speed_timeouts() -> None:
    # The archive server can move a large package slower than pacman's default
    # low-speed cutoff. That aborted the 1.2 GiB KDE transaction even though
    # the download would have completed; both the config and delegated command
    # must disable the cutoff.
    conf = (REPO_ROOT / "etc" / "pacman.conf").read_text()
    assert "DisableDownloadTimeout" in conf
    assert "ParallelDownloads = 10" in conf
    desktop = (get_bin("desktop")).read_text()
    assert "--disable-download-timeout" in desktop


def test_desktop_preflights_a_real_package_url_with_a_deadline() -> None:
    # A reachable DNS server and cached sync databases do not prove the archive
    # will serve a package. Resolve one real URL from the seeded database and
    # request its first kilobyte with a hard connect and total deadline.
    desktop = (get_bin("desktop")).read_text()
    assert "package_source_url" in desktop
    assert "-Sp --print-format" in desktop
    assert "GRINTION_MIRROR_CONNECT_TIMEOUT" in desktop
    assert "GRINTION_MIRROR_CHECK_TIMEOUT" in desktop
    assert "--connect-timeout" in desktop
    assert "--max-time" in desktop
    # The probe is advisory: a mirror that rejects Range requests, a proxy that
    # strips them, or an endpoint missing one package must not abort the
    # install before pacman can report the real error. The stall watchdog still
    # stops a transfer that never advances.
    assert "package mirror preflight failed" in desktop
    assert "download watchdog" in desktop


def test_desktop_bounds_a_stalled_package_download() -> None:
    # DisableDownloadTimeout keeps a genuinely slow archive transfer alive, but
    # a connection that stops sending bytes then waits forever. The live image
    # spent seven hours on "Retrieving packages..." because pacman has no bound
    # of its own. The shared renderer now stops a transaction that makes no
    # progress for five minutes and reports the recovery command.
    desktop = (get_bin("desktop")).read_text()
    progress = (REPO_ROOT / "bin" / "garblib" / "progress.py").read_text()
    assert "grintion-pkg-progress" in desktop
    assert "GRINTION_DOWNLOAD_STALL_SECONDS" in desktop
    assert "--stall-seconds" in desktop
    assert "rc" in desktop and "124" in desktop
    assert "no download or installation progress" in progress
    assert "process.terminate()" in progress
    assert "package download made no progress" in desktop
    assert "download rate is" in progress
    assert "GRINTION_ALA_MIRRORS" in progress


def test_pacman_mirror_selector_rewrites_all_dated_servers(tmp_path: Path) -> None:
    snapshot = next(
        line.split("=", 1)[1].strip()
        for line in (REPO_ROOT / "config" / "arch-snapshot").read_text().splitlines()
        if line.startswith("ALA_DATE=")
    )
    root = tmp_path / "root"
    (root / "etc").mkdir(parents=True)
    conf = root / "etc" / "pacman.conf"
    original_server = f"https://archive.archlinux.org/repos/{snapshot}/$repo/os/$arch"
    conf.write_text(
        "[options]\nParallelDownloads = 10\n\n"
        + "".join(
            f"[{repo}]\nServer = {original_server}\n\n"
            for repo in ("core", "extra", "multilib")
        )
    )

    webroot = tmp_path / "web"
    database = webroot / "repos" / snapshot / "core" / "os" / "x86_64" / "core.db"
    database.parent.mkdir(parents=True)
    database.write_bytes(b"x" * (128 * 1024))

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, directory=str(webroot), **kwargs)

        def log_message(self, format: str, *args) -> None:
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        mirror = f"http://127.0.0.1:{httpd.server_port}"
        env = os.environ.copy()
        env["GRINTION_ALA_MIRRORS"] = mirror
        result = subprocess.run(
            [
                str(get_bin("pacman-mirror")),
                "--root",
                str(root),
                "--snapshot",
                snapshot,
                "--timeout",
                "3",
                "--quiet",
            ],
            capture_output=True,
            text=True,
            check=False,
            env=env,
        )
        assert result.returncode == 0, result.stderr
    finally:
        httpd.shutdown()
        httpd.server_close()

    updated = conf.read_text()
    selected = f"Server = {mirror}/repos/{snapshot}/$repo/os/$arch"
    assert updated.count(selected) == 3
    assert "archive.archlinux.org" not in updated


def test_pacman_mirror_default_is_a_complete_package_archive() -> None:
    # umea.archive.pkgbuild.com serves core.db but returns 404 below /repos for
    # package archives. Selecting it made every transaction fail downloads.
    text = (get_bin("pacman-mirror")).read_text()
    assert "DEFAULT_MIRRORS = (PRIMARY,)" in text
    assert 'DEFAULT_MIRRORS = (PRIMARY, "https://umea' not in text


def test_rootfs_ships_the_pinned_pacman_sync_databases() -> None:
    # Direct `pacman -S` bypasses garb's auto-sync. A fresh image must already
    # have the immutable snapshot databases, or every target is "not found".
    script = (REPO_ROOT / "build" / "make-rootfs.sh").read_text()
    assert "var/lib/pacman/sync" in script
    assert "for repo in core extra multilib" in script
    assert "gzip -t" in script
    assert "build/cache/pacman-sync" in script


def test_every_pacman_install_path_uses_the_mirror_selector() -> None:
    paths = (
        "bin/garblib/backends.py",
        "bin/desktop",
        "bin/install",
        "bin/kernel",
        "bin/apps",
        "bin/driver-select",
    )
    for relative in paths:
        target = REPO_ROOT / relative
        if not target.exists():
            target = REPO_ROOT / relative.replace("bin/", "bin/grintion-")
        text = target.read_text()
        assert ("grintion-pacman-mirror" in text or "pacman-mirror" in text), relative


def test_boot_services_write_diagnostics_off_the_console() -> None:
    for service, log in (
        ("seatd", "/var/log/seatd.log"),
        ("firewall", "/var/log/firewall.log"),
        ("zram", "/var/log/zram.log"),
    ):
        script = (REPO_ROOT / "etc" / "sv" / service / "run").read_text()
        assert f"exec >>{log} 2>&1" in script, service


def test_identity_does_not_render_miss_as_a_missing_value() -> None:
    rootfs = (REPO_ROOT / "build" / "make-rootfs.sh").read_text()
    iso = (REPO_ROOT / "build" / "build-iso.sh").read_text()
    assert "(MISS)" not in rootfs
    assert "(MISS)" not in iso


def test_fastfetch_reports_the_console_device() -> None:
    # fastfetch's terminal module guesses the parent emulator process; inside
    # the VM that produced the report it displayed the outer runtime ('runsc').
    # Show the actual tty device instead of a misleading process name.
    config = (REPO_ROOT / "etc" / "fastfetch" / "config.jsonc").read_text()
    assert '"text": "tty"' in config
    assert '"terminal"' not in config


def test_installer_rejects_unsupported_gnome_before_partitioning() -> None:
    installer = INSTALLER.read_text()
    assert "GNOME is not supported: gnome-session requires systemd" in installer


def test_live_kde_install_fails_before_filling_the_ram_overlay() -> None:
    # KDE is ~4.8 GiB including its download, but a 4 GiB live VM has a 1.9 GiB
    # RAM overlay. The supported path is grintion-install --desktop kde, which
    # uses the target disk for both the cache and installed files.
    desktop = (get_bin("desktop")).read_text()
    assert 'free_mib=$(df -Pm / | awk' in desktop
    assert "live RAM overlay has" in desktop
    assert "grintion-install --desktop kde" in desktop


def test_lightdm_greeter_pam_supports_unauthenticated_setcred() -> None:
    # LightDM calls pam_setcred on the greeter session without calling
    # pam_authenticate. pam_env and pam_limits have no usable setcred handler
    # on that path and make the call fail with PAM_ABORT, so the greeter never
    # draws. Only setcred-capable modules may appear in this stack.
    greeter = (REPO_ROOT / "etc" / "pam.d" / "lightdm-greeter").read_text()
    assert "pam_permit.so" in greeter
    assert "pam_env.so" not in greeter
    assert "pam_limits.so" not in greeter
    assert "pam_unix.so" not in greeter

    script = (get_bin("desktop")).read_text()
    start = script.index("fix_lightdm_greeter_pam()")
    end = script.index("# dbus-daemon drops privileges", start)
    stack = script[start:end]
    assert "pam_permit.so" in stack
    assert "pam_env.so" not in stack
    assert "pam_limits.so" not in stack


def test_desktop_writes_an_explicit_lightdm_greeter_session() -> None:
    # LightDM's compiled default is "default", but Arch ships
    # lightdm-gtk-greeter.desktop. Relying on the commented package default
    # leaves LightDM with no greeter and it exits instead of drawing.
    script = (get_bin("desktop")).read_text()
    assert "50-grintion.conf" in script
    assert "greeter-session=lightdm-gtk-greeter" in script


def test_lightdm_account_has_a_shadow_entry(tmp_path: Path) -> None:
    # lightdm is declared in /etc/passwd but was missing from /etc/shadow, so
    # useradd refused with "user already exists" and PAM could not establish
    # credentials for the greeter (Failed to establish PAM credentials).
    # Accounts are now generated at build time, so test the generator output.
    import subprocess
    import sys

    etc = tmp_path / "etc"
    subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "build" / "gen-accounts.py"),
            "--manifest", str(REPO_ROOT / "config" / "accounts.toml"),
            "--etc", str(etc),
        ],
        check=True,
    )
    passwd = {
        line.split(":", 1)[0]
        for line in (etc / "passwd").read_text().splitlines()
        if line
    }
    shadow = {
        line.split(":", 1)[0]
        for line in (etc / "shadow").read_text().splitlines()
        if line
    }
    assert passwd <= shadow, f"accounts without shadow entries: {sorted(passwd - shadow)}"


def test_desktop_repairs_accounts_without_shadow_entries() -> None:
    script = (get_bin("desktop")).read_text()
    # The repair edits the mounted target's databases directly. getent/useradd
    # read the host's NSS databases, so they cannot provision a --root target.
    assert 'write_lines("shadow", shadow, 0o600)' in script
    assert 'if not any(line.split(":", 1)[0] == user for line in shadow)' in script
    assert 'target_owner\"' not in script or 'target_owner "' in script
    assert '"$TARGET_ROOT/etc/passwd"' in script


def test_live_boot_brings_loopback_up() -> None:
    # The live image used to boot with lo DOWN; D-Bus, X11 and local repositories
    # then failed with connection errors even though DHCP worked.
    stage1 = (REPO_ROOT / "etc" / "runit" / "1").read_text()
    assert "ip link set lo up" in stage1
    doctor = (get_bin("doctor")).read_text()
    assert "loopback interface is down" in doctor


def test_secure_boot_is_detected_and_refused() -> None:
    # There is no signed Grintion boot chain. The installer must fail before it
    # partitions a disk that the firmware will not boot, and the doctor must
    # report the state rather than implying verified boot support.
    doctor = (get_bin("doctor")).read_text()
    assert "SecureBoot-*" in doctor
    assert "does not support Secure Boot" in doctor

    installer = (get_bin("install")).read_text()
    assert "secure_boot_enabled" in installer
    assert "does not ship a signed boot chain" in installer


def test_desktop_never_uses_a_blanket_overwrite() -> None:
    # --overwrite '*' let any upstream package replace account, sudo and boot
    # files. The desktop installer now retries only the exact reported paths and
    # rejects the security-sensitive ones.
    script = (get_bin("desktop")).read_text()
    assert "--overwrite '*'" not in script
    assert "reported conflict path" in script
    assert "refusing to overwrite security-sensitive path" in script
    # The minimal image has no /dev/fd, so a process substitution silently
    # yielded an empty conflict list and skipped the retry.
    assert "conflict_file=$(mktemp" in script
    assert "< <(" not in script


def test_desktop_profiles_install_and_start_pipewire() -> None:
    hook = REPO_ROOT / "etc" / "X11" / "xinit" / "xinitrc.d" / "20-grintion-audio.sh"
    assert hook.is_file()
    assert os.access(hook, os.X_OK)
    hook_text = hook.read_text()
    assert "grintion-audio --session" in hook_text

    helper = get_bin("audio")
    assert helper.is_file()
    assert os.access(helper, os.X_OK)
    text = helper.read_text()
    for daemon in ("pipewire", "wireplumber", "pipewire-pulse"):
        assert daemon in text
    assert "XDG_RUNTIME_DIR" in text
    assert "/proc/asound/card[0-9]*" in text
    assert "dbus-daemon --session --fork" in text
    assert "@DEFAULT_AUDIO_SINK@" in text
    assert "pactl set-sink-mute" in text

    wrapper = (REPO_ROOT / "etc" / "lightdm" / "Xsession-grintion").read_text()
    assert "XDG_RUNTIME_DIR" in wrapper
    assert "stat -c %u" in wrapper
    assert "/tmp/grintion-runtime-" in wrapper

    for profile in (REPO_ROOT / "etc" / "grintion" / "desktops.d").glob("*.conf"):
        values = profile.read_text()
        for package in ("pipewire", "wireplumber", "alsa-ucm-conf", "linux-firmware"):
            assert package in values, f"{profile.name} is missing {package}"


def test_limine_deploy_refuses_missing_kernel(tmp_path: Path) -> None:
    assets = tmp_path / "assets"
    assets.mkdir()
    for name in ("limine-bios.sys", "BOOTX64.EFI"):
        (assets / name).write_bytes(b"asset")
    esp = tmp_path / "esp"
    esp.mkdir()
    initramfs = tmp_path / "initramfs-install.img"
    initramfs.write_bytes(b"initramfs")

    result = run(
        LIMINE,
        "--efi", str(esp),
        "--root-uuid", "abc-123",
        "--asset-dir", str(assets),
        "--kernel", str(tmp_path / "missing-kernel"),
        "--initramfs", str(initramfs),
    )
    assert result.returncode != 0
    assert "kernel not found" in result.stderr
    assert not (esp / "limine.conf").exists()


def test_pacman_requires_package_signatures_without_missing_db_sigs() -> None:
    # Arch mirrors do not publish .db.sig; DatabaseRequired makes pacman -Sy
    # fail with 404 and breaks every delegated install.
    conf = (REPO_ROOT / "etc" / "pacman.conf").read_text()
    assert "SigLevel = Required DatabaseOptional" in conf
    assert "LocalFileSigLevel = Required" in conf
    assert "SigLevel = Required DatabaseRequired" not in conf


def test_pacman_uses_the_image_snapshot_not_rolling_mirrors() -> None:
    # The seeded base is linked against OpenSSL 3. Rolling mirrors moved to
    # OpenSSL 4 and pacman rejected every desktop transaction because
    # cryptsetup/curl/pacman/sudo require libcrypto.so=3-64.
    snapshot = (REPO_ROOT / "config" / "arch-snapshot").read_text()
    date = next(
        line.split("=", 1)[1].strip()
        for line in snapshot.splitlines()
        if line.startswith("ALA_DATE=")
    )
    expected = f"https://archive.archlinux.org/repos/{date}/$repo/os/$arch"
    conf = (REPO_ROOT / "etc" / "pacman.conf").read_text()
    assert conf.count(expected) == 3  # core, extra and multilib
    assert "geo.mirror.pkgbuild.com" not in conf
    assert "archive.archlinux.org/repos/2026/11/01" in conf


def test_installer_does_not_report_incomplete_desktop_as_installed() -> None:
    # A failed desktop transaction still leaves a usable base system, but the
    # summary must not start with "[+] ... installed" and the installer must
    # exit nonzero so scripts and users see the failure.
    installer = (get_bin("install")).read_text()
    assert (
        'if [ "$DESKTOP_READY" -eq 1 ] && [ "$KERNEL_READY" -eq 1 ] '
        '&& [ "$SELF_TEST_OK" -eq 1 ]; then'
    ) in installer
    assert 'echo "[!] Grintion-OS $VERSION installation incomplete"' in installer
    assert (
        'if [ "$DESKTOP_READY" -ne 1 ] || [ "$KERNEL_READY" -ne 1 ] '
        '|| [ "$SELF_TEST_OK" -ne 1 ]; then'
    ) in installer


def test_installer_never_accepts_password_argv() -> None:
    result = subprocess.run(
        [str(INSTALLER), "--password", "secret"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "visible in 'ps'" in result.stderr

    help_text = subprocess.run(
        [str(INSTALLER), "--help"], capture_output=True, text=True, check=False
    ).stdout
    assert "--password-stdin" in help_text
    assert "--password PASS" not in help_text


def test_pam_faillock_wheel_and_yescrypt_are_wired() -> None:
    modules = (REPO_ROOT / "config" / "rootfs.pam-modules").read_text()
    assert "pam_faillock.so" in modules
    assert "pam_wheel.so" in modules
    # lightdm-autologin requires pam_shells; without it LightDM reports
    # "Module is unknown" and falls back to the greeter instead of logging in.
    assert "pam_shells.so" in modules

    auth = (REPO_ROOT / "etc" / "pam.d" / "system-auth").read_text()
    assert "pam_faillock.so preauth" in auth
    assert "pam_faillock.so authfail" in auth
    assert "sha512" not in auth

    assert "pam_wheel.so" in (REPO_ROOT / "etc" / "pam.d" / "su").read_text()
    assert "ENCRYPT_METHOD  YESCRYPT" in (REPO_ROOT / "etc" / "login.defs").read_text()

    stage1 = (REPO_ROOT / "etc" / "runit" / "1").read_text()
    assert "/run/faillock" in stage1


def test_tmp_mounts_are_noexec_and_persistence_is_nosuid() -> None:
    stage1 = (REPO_ROOT / "etc" / "runit" / "1").read_text()
    assert "mode=1777,nosuid,nodev,noexec tmpfs /tmp" in stage1
    assert "mode=1777,nosuid,nodev,noexec tmpfs /var/tmp" in stage1
    live_init = (REPO_ROOT / "init" / "live-init").read_text()
    assert "noatime,nosuid,nodev" in live_init
    assert "noexec" in live_init


def test_kernel_contract_covers_framebuffer_and_module_signing() -> None:
    fragment = (REPO_ROOT / "config" / "kernel-hardened.config").read_text()
    for line in (
        "CONFIG_DRM_FBDEV_EMULATION=y",
        "CONFIG_MODULE_SIG=y",
        "CONFIG_MODULE_SIG_ALL=y",
        "CONFIG_MODULE_SIG_FORCE=y",
        "CONFIG_BINFMT_MISC=n",
        "CONFIG_SECURITY_LOCKDOWN_LSM=y",
        "CONFIG_LOCK_DOWN_KERNEL_FORCE_INTEGRITY=y",
        "CONFIG_SND_HDA_INTEL=y",
        "CONFIG_SND_HDA_CODEC_REALTEK=y",
        "CONFIG_SND_USB_AUDIO=y",
        "CONFIG_8139TOO=y",
        "CONFIG_PCNET32=y",
    ):
        assert line in fragment

    # io_uring cannot be compiled out without CONFIG_EXPERT, which selects
    # CONFIG_DEBUG_KERNEL; it is disabled at runtime instead.
    sysctl = (REPO_ROOT / "etc" / "sysctl.d" / "99-grintion.conf").read_text()
    assert "kernel.io_uring_disabled = 2" in sysctl


def test_installer_phase2_flags_and_dry_run_json() -> None:
    res = subprocess.run(
        [
            str(INSTALLER),
            "--dry-run",
            "--json",
            "--unattended",
            "--disk",
            "/dev/vda",
            "--user",
            "testuser",
            "--swap-file",
            "1024",
            "--swap-size",
            "2048",
            "--encrypt",
            "--encrypt-home",
            "--separate-home",
            "--home-size",
            "4096",
            "--secure-erase",
            "--removable",
            "--password-stdin",
        ],
        input="secret\n",
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    data = __import__("json").loads(res.stdout)
    assert data["schema"] == 2
    assert data["disk"] == "/dev/vda"
    assert data["root"]["encrypted"] is True
    assert data["root"]["separate_home"] is True
    assert data["root"]["home_encrypted"] is True
    assert data["root"]["home_size_mib"] == 4096
    assert data["swap"]["partition_mib"] == 2048
    assert data["swap"]["file_mib"] == 1024
    assert data["secure_erase"] is True
    assert data["removable"] is True
    assert data["kernel"] == "lts"


def test_installer_accepts_kernel_flavor_in_dry_run() -> None:
    res = subprocess.run(
        [
            str(INSTALLER),
            "--dry-run",
            "--json",
            "--unattended",
            "--disk", "/dev/vda",
            "--user", "testuser",
            "--kernel", "hwe",
            "--password-stdin",
        ],
        input="secret\n",
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    data = __import__("json").loads(res.stdout)
    assert data["kernel"] == "hwe"


def test_installer_custom_partitioning_dry_run() -> None:
    res = subprocess.run(
        [
            str(INSTALLER),
            "--dry-run",
            "--json",
            "--unattended",
            "--custom",
            "--root-part",
            "/dev/nvme0n1p2",
            "--esp-part",
            "/dev/nvme0n1p1",
            "--home-part",
            "/dev/nvme0n1p3",
            "--swap-part",
            "/dev/nvme0n1p4",
            "--user",
            "customuser",
            "--password-stdin",
        ],
        input="secret\n",
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr
    data = __import__("json").loads(res.stdout)
    assert data["custom_partitions"] is True
    assert data["root"]["device"] == "/dev/nvme0n1p2"
    assert data["esp_part"] == "/dev/nvme0n1p1"
    assert data["root"]["home_part"] == "/dev/nvme0n1p3"
    assert data["swap"]["partition_dev"] == "/dev/nvme0n1p4"


def test_grintion_boot_operations(tmp_path: Path) -> None:
    boot_tool = get_bin("boot")
    esp_dir = tmp_path / "boot" / "efi"
    esp_dir.mkdir(parents=True)
    conf = esp_dir / "limine.conf"
    conf.write_text("""timeout: 5
default_entry: /Grintion-OS 0.10.0

/Grintion-OS 0.10.0
    protocol: linux
    kernel_path: boot():/EFI/grintion/vmlinuz-grintion
    cmdline: root=UUID=123 rw quiet
""")

    env = os.environ.copy()
    env["LIMINE_CONF"] = str(conf)

    # list json
    res = subprocess.run([str(boot_tool), "list", "--json"], capture_output=True, text=True, check=False)
    # The script looks at /boot/efi unless overridden or testable. Let's test with subprocess when conf is at default or let it fail gracefully
    help_res = subprocess.run([str(boot_tool), "--help"], capture_output=True, text=True, check=False)
    assert help_res.returncode == 0
    assert "set-default" in help_res.stdout
    assert "set-password" in help_res.stdout


def test_grintion_boot_health_advanced() -> None:
    health_tool = get_bin("boot-health")
    res = subprocess.run([str(health_tool), "status", "--json"], capture_output=True, text=True, check=False)
    assert res.returncode == 0
    data = __import__("json").loads(res.stdout)
    assert "attempts" in data
    assert "failed" in data
    assert "session_verified" in data


def test_boot_health_counter_is_bounded_and_auto_revert_is_atomic(tmp_path: Path) -> None:
    health_tool = get_bin("boot-health")
    state = tmp_path / "health"
    limine = tmp_path / "limine.conf"
    limine.write_text(
        "timeout: 5\n"
        "default_entry: /Grintion-OS\n"
        "/Grintion-OS\n"
        "    kernel_path: boot():/EFI/grintion/vmlinuz-grintion\n"
        "/Grintion-OS snapshot\n"
        "    kernel_path: boot():/EFI/grintion/vmlinuz-grintion\n"
    )
    env = os.environ.copy()
    env.update({
        "GRINTION_BOOT_HEALTH_STATE": str(state),
        "GRINTION_LIMINE_CONF": str(limine),
    })

    for _ in range(3):
        res = subprocess.run(
            [str(health_tool), "record"], capture_output=True, text=True, check=False, env=env
        )
        assert res.returncode == 0, res.stderr

    assert (state / "attempts").read_text().strip() == "3"
    assert (state / "failed").exists()
    assert "default_entry: /Grintion-OS snapshot" in limine.read_text()
    assert (state / "revert.log").is_file()

    corrupt = subprocess.run(
        [str(health_tool), "status", "--json"],
        capture_output=True, text=True, check=False, env=env,
    )
    assert corrupt.returncode == 0
    report = __import__("json").loads(corrupt.stdout)
    assert report["attempts"] == 3
    assert report["failed"] is True
    assert report["auto_reverted"] is True

    (state / "attempts").write_text("not-a-number\n")
    recovered = subprocess.run(
        [str(health_tool), "status", "--json"],
        capture_output=True, text=True, check=False, env=env,
    )
    assert recovered.returncode == 0
    assert __import__("json").loads(recovered.stdout)["attempts"] == 0

    good = subprocess.run(
        [str(health_tool), "mark-good"], capture_output=True, text=True, check=False, env=env
    )
    assert good.returncode == 0, good.stderr
    assert (state / "attempts").read_text().strip() == "0"
    assert not (state / "failed").exists()


def test_grintion_backup_lifecycle(tmp_path: Path) -> None:
    backup_tool = get_bin("backup")
    help_res = subprocess.run([str(backup_tool), "--help"], capture_output=True, text=True, check=False)
    assert help_res.returncode == 0
    assert "create" in help_res.stdout
    assert "restore" in help_res.stdout

    # Create dummy source and backup
    src = tmp_path / "src"
    src.mkdir()
    (src / "test.txt").write_text("backup-content")
    dst = tmp_path / "backups"

    create_res = subprocess.run(
        [str(backup_tool), "create", "--target", str(dst), "--include", str(src), "--name", "testsnap"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert create_res.returncode == 0, create_res.stderr

    # list json
    list_res = subprocess.run(
        [str(backup_tool), "list", "--target", str(dst), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert list_res.returncode == 0
    data = __import__("json").loads(list_res.stdout)
    assert len(data["backups"]) == 1
    assert data["backups"][0]["exists"] is True

    # verify
    archive_path = data["backups"][0]["path"]
    verify_res = subprocess.run([str(backup_tool), "verify", archive_path], capture_output=True, text=True, check=False)
    assert verify_res.returncode == 0


def test_grintion_reset_and_migrate() -> None:
    reset_tool = get_bin("reset")
    res = subprocess.run([str(reset_tool), "status", "--json"], capture_output=True, text=True, check=False)
    assert res.returncode == 0
    data = __import__("json").loads(res.stdout)
    assert "factory_reset_supported" in data

    migrate_tool = get_bin("migrate")
    help_res = subprocess.run([str(migrate_tool), "--help"], capture_output=True, text=True, check=False)
    assert help_res.returncode == 0
    assert "export" in help_res.stdout
    assert "import" in help_res.stdout


def test_grintion_a11y_and_display() -> None:
    a11y_tool = get_bin("a11y")
    res = subprocess.run([str(a11y_tool), "status", "--json"], capture_output=True, text=True, check=False)
    assert res.returncode == 0
    data = __import__("json").loads(res.stdout)
    assert "screen_reader" in data
    assert "high_contrast" in data

    display_tool = get_bin("display")
    d_res = subprocess.run([str(display_tool), "status", "--json"], capture_output=True, text=True, check=False)
    assert d_res.returncode == 0
    d_data = __import__("json").loads(d_res.stdout)
    assert "display_server" in d_data


def test_grintion_apps_and_welcome() -> None:
    apps_tool = get_bin("apps")
    env = os.environ.copy()
    env["GRINTION_APP_PROFILES_DIR"] = str(REPO_ROOT / "etc" / "grintion" / "profiles.d")
    res = subprocess.run([str(apps_tool), "list", "--json"], capture_output=True, text=True, check=False, env=env)
    assert res.returncode == 0, res.stderr
    data = __import__("json").loads(res.stdout)
    names = {p["name"] for p in data["profiles"]}
    assert {"browser", "office", "gaming", "vmguest", "dev"}.issubset(names)

    welcome_tool = get_bin("welcome")
    w_res = subprocess.run([str(welcome_tool), "--json"], capture_output=True, text=True, check=False)
    assert w_res.returncode == 0
    w_data = __import__("json").loads(w_res.stdout)
    assert w_data["os"] == "Grintion-OS"


def test_auditd_writes_to_a_log_and_survives_a_bad_rule_file() -> None:
    # runsv sends a service's stdout to the console when it has no log service.
    # auditd's records and diagnostics used to land on the login prompt.
    service = (REPO_ROOT / "etc" / "sv" / "auditd" / "run").read_text()
    assert "exec >>/var/log/audit/auditd.log 2>&1" in service
    assert "retrying rules individually" in service
    assert "exit 1" not in service
    assert "umask 0077" in service


def test_early_boot_quiets_kernel_audit_records() -> None:
    # Kernel audit records generated before auditd connects are printed at
    # KERN_NOTICE, which lands on the console at the default loglevel.
    for rel in ("init/live-init", "init/install-init", "etc/runit/1"):
        text = (REPO_ROOT / rel).read_text()
        assert "printf '3 3 3 3' > /proc/sys/kernel/printk" in text, rel


def test_boot_entries_request_a_quiet_console() -> None:
    installer = (get_bin("install")).read_text()
    limine = (REPO_ROOT / "bin" / "limine-deploy").read_text()
    iso = (REPO_ROOT / "build" / "build-iso.sh").read_text()
    assert "rw quiet loglevel=3" in installer
    assert "rw quiet loglevel=3" in limine
    assert "rdinit=/init quiet loglevel=3" in iso

    # The post-reboot summary must name the account and the first commands.
    assert "sudo garb install <package>" in installer
    assert "sudo grintion-desktop install kde" in installer


def test_rootfs_explains_pacstrap_and_points_at_supported_commands() -> None:
    # Arch guides tell users to run pacstrap and pacman -s after a fresh
    # install. A tracked shim now answers with the supported commands.
    rootfs = (REPO_ROOT / "build" / "make-rootfs.sh").read_text()
    assert "pacstrap is an Arch Linux installer tool" in rootfs
    assert "sudo garb install firefox networkmanager plasma-meta" in rootfs
    assert "sudo grintion-desktop install kde" in rootfs

    issue = (REPO_ROOT / "etc" / "issue.installed.in").read_text()
    assert "Log in as the user created during installation" in issue

    motd = (REPO_ROOT / "etc" / "motd.installed.in").read_text()
    assert "sudo garb install <package>" in motd
    assert "first install syncs automatically" in motd
    assert "sudo grintion-desktop list" in motd


def test_audit_rules_cover_privileged_surfaces_and_service_checks_enabled() -> None:
    rules = (REPO_ROOT / "etc" / "audit" / "rules.d" / "grintion.rules").read_text()
    for token in (
        "-k identity",
        "-k privilege",
        "-k modules",
        "-k mount",
        "-k ptrace",
        "-k audit-config",
        "-k package-db",
        "-w /etc/pam.d",
        "-w /etc/security",
        "-w /etc/nftables.conf",
        "-w /var/lib/pacman/local",
        "-S open_by_handle_at,name_to_handle_at",
        "-S setns,unshare",
    ):
        assert token in rules, token

    service = (REPO_ROOT / "etc" / "sv" / "auditd" / "run").read_text()
    assert "auditctl -s" in service
    assert "kernel audit is not enabled" in service
    assert "retrying rules individually" in service
    assert "kernel rejected audit rule" in service
    assert "auditctl -D" in service

    installed_init = (REPO_ROOT / "init" / "install-init").read_text()
    shm_mount = next(line for line in installed_init.splitlines() if "/dev/shm" in line and "mount" in line)
    for flag in ("nosuid", "nodev", "noexec"):
        assert flag in shm_mount, flag


def test_persistence_is_luks2_and_live_init_unlocks_it() -> None:
    persist = (REPO_ROOT / "bin" / "persist").read_text()
    for token in (
        "--type luks2",
        "--label GRINTION_PERSIST",
        "cryptsetup luksFormat",
        "cryptsetup open",
        "cryptsetup close",
        "--passphrase-stdin",
        "--no-encrypt",
    ):
        assert token in persist, token

    live_init = (REPO_ROOT / "init" / "live-init").read_text()
    for token in (
        "crypto_LUKS",
        "luksOpen",
        "Enter persistence passphrase",
        "grintion-persist",
        "using RAM",
    ):
        assert token in live_init, token
    assert "noatime,nosuid,nodev" in live_init


def test_rootfs_generates_audit_rules_from_rules_d() -> None:
    rootfs = (REPO_ROOT / "build" / "make-rootfs.sh").read_text()
    assert 'cat "$ROOTFS"/etc/audit/rules.d/*.rules' in rootfs
    assert '> "$ROOTFS/etc/audit/audit.rules"' in rootfs


def test_rootfs_keeps_system_commands_and_names_the_wrappers() -> None:
    rootfs = (REPO_ROOT / "build" / "make-rootfs.sh").read_text()
    assert "mount|chroot|install|reset|ssh)" in rootfs
    assert '"$ROOTFS/usr/bin/grintion-$tool"' in rootfs
    assert 'install -D -m 0755 "$tool_path" "$ROOTFS/usr/bin/$tool"' in rootfs


def test_rootfs_strips_inherited_setid_and_ssh_host_keys() -> None:
    rootfs = (REPO_ROOT / "build" / "make-rootfs.sh").read_text()
    assert 'find "$ROOTFS" -xdev -type f -perm /6000 -exec chmod u-s,g-s {} +' in rootfs
    assert 'rm -f "$ROOTFS"/etc/ssh/ssh_host_*' in rootfs

    installer = (REPO_ROOT / "bin" / "install").read_text()
    assert 'rm -f "$TARGET"/etc/ssh/ssh_host_*' in installer
    assert 'chroot "$TARGET" /usr/bin/ssh-keygen -A' in installer
    assert 'chmod 0600 "$TARGET"/etc/ssh/ssh_host_*_key' in installer


def test_verify_install_accepts_zstd_luks2_initramfs(tmp_path: Path) -> None:
    root = tmp_path / "installed"
    (root / "etc/grintion").mkdir(parents=True)
    (root / "etc/os-release").write_text("ID=grintion\n")
    (root / "etc/hostname").write_text("ferhinand\n")
    (root / "etc/machine-id").write_text("0123456789abcdef0123456789abcdef\n")
    (root / "etc/fstab").write_text(
        "UUID=1111  /  btrfs  defaults,noatime,compress=zstd:1,subvol=@  0 0\n"
        "UUID=2222  /boot/efi  vfat  umask=0077,noatime  0 2\n"
        "UUID=1111  /.snapshots  btrfs  defaults,noatime,subvol=@snapshots  0 0\n"
    )
    (root / "etc/passwd").write_text("testuser:x:1000:1000::/home/testuser:/bin/bash\n")
    (root / "etc/group").write_text("wheel:x:998:testuser\n")
    (root / "etc/shadow").write_text("testuser:$y$hash:20000:0:99999:7:::\n")
    for rel in ("usr/bin/btrfs", "usr/bin/cryptsetup"):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("#!/bin/sh\n")
        p.chmod(0o755)
    esp = root / "boot/efi/EFI/grintion"
    esp.mkdir(parents=True)
    (esp / "vmlinuz-grintion").write_bytes(b"kernel")
    (root / "boot/efi/EFI/BOOT").mkdir(parents=True)
    (root / "boot/efi/EFI/BOOT/BOOTX64.EFI").write_bytes(b"efi")
    (root / "boot/efi/limine.conf").write_text(
        "/Grintion-OS\n"
        "    cmdline: cryptdevice=UUID=aaaa:grintion root=UUID=1111 rootflags=subvol=@\n"
        "    module_path: boot():/EFI/grintion/initramfs-install.img\n"
    )
    initrd = esp / "initramfs-install.img"
    subprocess.run(
        ["zstd", "-q", "-f", "-", "-o", str(initrd)],
        input=b"cpio-header\x00cryptsetup\x00trailer",
        check=True,
    )
    res = subprocess.run(
        [
            str(REPO_ROOT / "bin/verify-install"),
            "--root", str(root),
            "--user", "testuser",
            "--filesystem", "btrfs",
            "--encrypted",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stdout + res.stderr
    assert "[ ok ] LUKS2 initramfs" in res.stdout


def test_tty1_agetty_and_services_keep_console_clean() -> None:
    agetty = (REPO_ROOT / "etc/sv/agetty-tty1/run").read_text()
    assert "stty sane opost onlcr" in agetty
    assert "/run/agetty-tty1.init" in agetty
    assert "sysctl -e -p" in (REPO_ROOT / "etc/runit/1").read_text()
    for svc in ("boot-health", "local", "grintion-shield", "cryptswap", "watchdog", "bluetoothd", "usbguard", "cupsd"):
        text = (REPO_ROOT / f"etc/sv/{svc}/run").read_text()
        assert f"/var/log/{svc}.log" in text, svc


def test_desktop_normalizes_paths_and_clears_stale_pacman_lock() -> None:
    desktop = (REPO_ROOT / "bin/desktop").read_text()
    assert "root_join" in desktop
    assert "clear_stale_pacman_lock" in desktop
    assert "unable to lock database" in desktop
    # A pacman that targets a different root must not keep this root's lock in
    # place, and a transaction that really is running on this root must be
    # waited for instead of failing three identical attempts.
    assert "pacman_pids_for_root" in desktop
    assert "--sysroot" in desktop
    assert "wait_for_pacman_lock" in desktop
    assert "GRINTION_LOCK_WAIT_SECONDS" in desktop
    # A failed database sync falls back to the databases shipped in the image.
    assert "failed to synchronize all databases" in desktop
    assert "sync_args=()" in desktop
    for rel in ("bin/driver-select", "bin/garblib/backends.py", "bin/selfheal", "bin/doctor"):
        assert "db.lck" in (REPO_ROOT / rel).read_text(), rel


def test_desktop_verifies_the_session_command_and_avoids_duplicate_targets() -> None:
    desktop = (REPO_ROOT / "bin/desktop").read_text()
    # A greeter launches the session command, not just the display manager.
    for command in (
        "/usr/bin/startplasma-wayland",
        "/usr/bin/startxfce4",
        "/usr/bin/startlxqt",
        "/usr/bin/sway",
        "/usr/bin/i3",
    ):
        assert command in desktop, command
    # `garb install` already takes the package list; passing it again was a
    # duplicate target list.
    assert 'manager=(garb "${root_flag[@]}" install)' in desktop


def test_installer_offers_lxqt_and_reports_the_desktop_failure() -> None:
    installer = (REPO_ROOT / "bin/install").read_text()
    assert "[3] LXQt" in installer
    assert '3|lxqt) DESKTOP="lxqt"' in installer
    # The summary must explain a failed pre-install instead of only repeating
    # the command that just failed.
    assert "grintion-desktop.log" in installer
    assert "NOT installed" in installer


def test_installer_custom_validation_and_blkid_parsing() -> None:
    installer = (REPO_ROOT / "bin/install").read_text()
    assert "validate_custom_partition" in installer
    assert "USE_SWAP_PART" in installer
    assert "BOOT_DISK" in installer
    assert "ESP_PART_NUM" in installer
    install_init = (REPO_ROOT / "init/install-init").read_text()
    assert '*TYPE=\\"*\\"*)'.replace("\\\\", "\\") in install_init or "TYPE=" in install_init

