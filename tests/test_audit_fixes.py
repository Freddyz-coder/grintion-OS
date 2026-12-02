from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import uuid
from importlib.machinery import SourceFileLoader
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def get_bin(name: str) -> Path:
    path = REPO_ROOT / "bin" / name
    if path.exists():
        return path
    clean = name.removeprefix("grintion-")
    for candidate in (REPO_ROOT / "bin" / clean, REPO_ROOT / "bin" / f"grintion-{clean}"):
        if candidate.exists():
            return candidate
    return path


INSTALL = get_bin("install")
DESKTOP = get_bin("desktop")
NETWORK = get_bin("network")
CONFIG = get_bin("config")
INTEGRITY = get_bin("integrity")
AUDIT = get_bin("audit")
GARB = get_bin("garb")
SERVICE = get_bin("service")
BOOT_HEALTH = get_bin("boot-health")
PROFILES = REPO_ROOT / "etc" / "grintion" / "desktops.d"
NETWORK_LIB = REPO_ROOT / "etc" / "grintion" / "network.lib.sh"


def run(command: list[str], *, env: dict | None = None, input_text: str | None = None):
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
        env=env,
        input=input_text,
    )


def load_module(name: str, path: Path):
    # bin/audit and bin/garb have no .py suffix, so spec_from_file_location
    # cannot infer a loader from the filename.
    loader = SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


# ---------------------------------------------------------------- installer


def installer(*flags: str):
    return run(
        [
            str(INSTALL),
            "--dry-run",
            "--json",
            "--unattended",
            "--disk",
            "/dev/vda",
            "--user",
            "testuser",
            "--password-stdin",
            *flags,
        ],
        input_text="secret\n",
    )


def test_installer_refuses_keep_home_without_a_separate_partition() -> None:
    result = installer("--keep-home")
    assert result.returncode != 0
    assert "requires an existing separate home" in result.stderr


def test_installer_refuses_encrypt_home_without_a_home_partition() -> None:
    result = installer("--encrypt-home")
    assert result.returncode != 0
    assert "requires a separate home" in result.stderr


def test_installer_refuses_keep_home_and_encrypt_home_together() -> None:
    result = installer(
        "--custom",
        "--esp-part", "/dev/vda1",
        "--root-part", "/dev/vda2",
        "--home-part", "/dev/vda4",
        "--keep-home",
        "--encrypt-home",
    )
    assert result.returncode != 0
    assert "cannot be combined" in result.stderr


def test_installer_rejects_removed_recovery_flags_and_home_size_for_btrfs() -> None:
    removed = installer("--recovery-partition")
    assert removed.returncode != 0
    assert "--recovery-partition" in removed.stderr

    removed_size = installer("--recovery-size", "1024")
    assert removed_size.returncode != 0
    assert "--recovery-size" in removed_size.stderr

    btrfs_home = installer("--filesystem", "btrfs", "--home-size", "4096")
    assert btrfs_home.returncode != 0
    assert "not supported on Btrfs" in btrfs_home.stderr


def test_installer_rejects_a_layout_that_leaves_no_room_for_root() -> None:
    result = installer("--swap-size", "9000", "--home-size", "9000")
    assert result.returncode != 0
    assert "disk layout needs" in result.stderr


def test_recovery_entries_and_initramfs_carry_the_command_closure() -> None:
    installer_text = (REPO_ROOT / "bin" / "install").read_text()
    assert (
        "cmdline: $ROOT_CMDLINE single grintion.recovery=1 "
        "$CONSOLE_ARGS$SERIAL_ARGS" in installer_text
    )
    assert 'SERIAL_ARGS=" grintion.serial=1"' in installer_text
    initramfs = (REPO_ROOT / "build" / "make-install-initramfs.sh").read_text()
    assert "grep poweroff reboot" in initramfs


# ---------------------------------------------------------------- desktop uninstall


def _desktop_target(tmp_path: Path) -> Path:
    target = tmp_path / "target"
    (target / "etc" / "grintion").mkdir(parents=True)
    (target / "var" / "service").mkdir(parents=True)
    (target / "usr" / "bin").mkdir(parents=True)
    (target / "var" / "service" / "display-manager").symlink_to(
        "/etc/sv/display-manager"
    )
    (target / "etc" / "grintion" / "display-manager").write_text("lightdm\n")
    other = target / "usr" / "bin" / "startplasma-wayland"
    other.write_text("#!/bin/sh\n")
    other.chmod(0o755)
    return target


def _stub_pacman(tmp_path: Path, returncode: int = 0) -> dict:
    directory = tmp_path / "stubbin"
    directory.mkdir(exist_ok=True)
    script = directory / "pacman"
    script.write_text(
        "#!/bin/sh\n"
        'printf \'%s\\n\' "$@" > "${PACMAN_LOG:?}"\n'
        'exit "${PACMAN_RC:-0}"\n'
    )
    script.chmod(0o755)
    # cmd_uninstall checks `id -u`; the stub keeps this test runnable without
    # a root test runner while pacman itself remains stubbed.
    id_stub = directory / "id"
    id_stub.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "-u" ]; then echo 0; exit 0; fi\n'
        'exec /usr/bin/id "$@" 2>/dev/null || exec /bin/id "$@"\n'
    )
    id_stub.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = f"{directory}:{env['PATH']}"
    env["PACMAN_LOG"] = str(tmp_path / "pacman.log")
    env["PACMAN_RC"] = str(returncode)
    env["GRINTION_DESKTOP_PROFILE_DIR"] = str(PROFILES)
    return env


def test_desktop_uninstall_keeps_base_packages_and_shared_display_manager(
    tmp_path: Path,
) -> None:
    target = _desktop_target(tmp_path)
    env = _stub_pacman(tmp_path)
    result = run([str(DESKTOP), "--root", str(target), "uninstall", "xfce"], env=env)
    assert result.returncode == 0, result.stderr

    requested = (tmp_path / "pacman.log").read_text().splitlines()
    for package in ("util-linux", "linux-firmware", "networkmanager", "pipewire"):
        assert package not in requested
    assert "xfce4" in requested
    assert (target / "var" / "service" / "display-manager").is_symlink()
    assert (target / "etc" / "grintion" / "display-manager").is_file()


def test_desktop_uninstall_force_can_remove_a_shared_package(tmp_path: Path) -> None:
    target = _desktop_target(tmp_path)
    env = _stub_pacman(tmp_path)
    result = run(
        [str(DESKTOP), "--root", str(target), "uninstall", "xfce", "--force"],
        env=env,
    )
    assert result.returncode == 0, result.stderr
    requested = (tmp_path / "pacman.log").read_text().splitlines()
    assert "util-linux" in requested


def test_desktop_uninstall_stops_on_package_manager_failure(tmp_path: Path) -> None:
    target = _desktop_target(tmp_path)
    env = _stub_pacman(tmp_path, returncode=1)
    result = run([str(DESKTOP), "--root", str(target), "uninstall", "xfce"], env=env)
    assert result.returncode != 0
    assert "package removal failed" in result.stderr
    assert (target / "var" / "service" / "display-manager").is_symlink()
    assert (target / "etc" / "grintion" / "display-manager").is_file()


# ---------------------------------------------------------------- network


def _network_env(tmp_path: Path) -> tuple[Path, dict]:
    config = tmp_path / "network.conf"
    config.write_text("# Grintion-OS network configuration\n")
    env = os.environ.copy()
    env["GRINTION_NETWORK_LIB"] = str(NETWORK_LIB)
    return config, env


def _network(config: Path, *args: str, env: dict):
    return run([str(NETWORK), "--config", str(config), "--no-apply", *args], env=env)


def test_dns_leak_test_reports_not_tested_instead_of_passing(tmp_path: Path) -> None:
    if not Path("/etc/resolv.conf").is_file():
        pytest.skip("no /etc/resolv.conf in this environment")
    config, env = _network_env(tmp_path)
    env.pop("GRINTION_DNS_LEAK_MOCK", None)
    result = _network(config, "dns-leak-test", "--json", env=env)
    assert result.returncode == 2
    payload = json.loads(result.stdout)
    assert payload["tested"] is False
    assert payload["dns_leak_detected"] is None


def test_saved_network_names_are_encoded_and_json_is_escaped(tmp_path: Path) -> None:
    config, env = _network_env(tmp_path)

    # The SSID is arbitrary, but it must be encoded as a filename rather than
    # used as a path component.
    traversal = _network(config, "save-network", "../../escape", "pass", env=env)
    assert traversal.returncode == 0, traversal.stderr
    assert not (tmp_path / "escape.conf").exists()
    saved_files = list((tmp_path / "saved-networks.d").glob("*.conf"))
    assert len(saved_files) == 1
    assert ".." not in saved_files[0].name

    saved = _network(config, "save-network", 'Net"work', "pa#ss", env=env)
    assert saved.returncode == 0, saved.stderr
    assert len(list((tmp_path / "saved-networks.d").glob("*.conf"))) == 2

    listing = _network(config, "saved-networks", "--json", env=env)
    assert listing.returncode == 0
    entries = {entry["ssid"] for entry in json.loads(listing.stdout)}
    assert 'Net"work' in entries
    assert "../../escape" in entries

    forgotten = _network(config, "forget-network", 'Net"work', env=env)
    assert forgotten.returncode == 0
    remaining = list((tmp_path / "saved-networks.d").glob("*.conf"))
    assert len(remaining) == 1
    assert "ssid = ../../escape" in remaining[0].read_text()


def test_network_status_does_not_split_interface_into_a_phantom_row(tmp_path: Path) -> None:
    config, env = _network_env(tmp_path)
    config.write_text("[interface eth0]\nmode = dhcp\n")
    result = _network(config, "status", env=env)
    assert result.returncode == 0, result.stderr
    assert "interface interface" not in result.stdout
    assert result.stdout.count("interface eth0") == 1


# ---------------------------------------------------------------- config


def _config_root(tmp_path: Path) -> Path:
    root = tmp_path / "root"
    etc = root / "etc"
    etc.mkdir(parents=True)
    (etc / "passwd").write_text(
        "root:x:0:0:root:/root:/bin/bash\n"
        "nobody:x:65534:65534:nobody:/:/usr/bin/nologin\n"
    )
    (etc / "group").write_text(
        "root:x:0:\n"
        "wheel:x:998:root\n"
        "nobody:x:65534:\n"
    )
    (etc / "shadow").write_text("root:*:19000:0:99999:7:::\n")
    (etc / "gshadow").write_text("root:!::\nwheel:!::root\n")
    skel = etc / "skel"
    skel.mkdir()
    (skel / ".bashrc").write_text("# skeleton\n")
    return root


def test_config_user_add_creates_a_complete_account(tmp_path: Path) -> None:
    root = _config_root(tmp_path)
    env = os.environ.copy()
    env["GRINTION_ROOT"] = str(root)
    result = run(
        [str(CONFIG), "user", "add", "qa-user", "--groups", "wheel"],
        env=env,
    )
    assert result.returncode == 0, result.stderr

    passwd = (root / "etc" / "passwd").read_text()
    assert "qa-user:x:1000:1000::/home/qa-user:/bin/bash" in passwd
    assert "65535" not in passwd.split("nobody", 1)[0]

    shadow = (root / "etc" / "shadow").read_text()
    assert "qa-user:!:0:99999:7:::" in shadow or "qa-user:!:" in shadow
    assert (root / "etc" / "shadow").stat().st_mode & 0o077 == 0

    group = (root / "etc" / "group").read_text()
    assert "qa-user:x:1000:" in group
    wheel_line = next(line for line in group.splitlines() if line.startswith("wheel:"))
    assert "qa-user" in wheel_line.split(":")[3].split(",")

    gshadow = (root / "etc" / "gshadow").read_text()
    wheel_gshadow = next(
        line for line in gshadow.splitlines() if line.startswith("wheel:")
    )
    assert "qa-user" in wheel_gshadow.split(":")[3].split(",")

    home = root / "home" / "qa-user"
    assert home.is_dir()
    assert home.stat().st_mode & 0o777 == 0o700
    assert (home / ".bashrc").is_file()
    if os.geteuid() == 0:
        assert home.stat().st_uid == 1000
        assert home.stat().st_gid == 1000


def test_config_timezone_rejects_unknown_and_traversal_values(tmp_path: Path) -> None:
    root = _config_root(tmp_path)
    env = os.environ.copy()
    env["GRINTION_ROOT"] = str(root)

    unknown = run([str(CONFIG), "set", "timezone", "Not/AZone"], env=env)
    assert unknown.returncode != 0
    assert "unknown timezone" in unknown.stderr

    traversal = run([str(CONFIG), "set", "timezone", "../../etc/passwd"], env=env)
    assert traversal.returncode != 0
    assert "invalid timezone" in traversal.stderr

    valid = run([str(CONFIG), "set", "timezone", "UTC"], env=env)
    assert valid.returncode == 0, valid.stderr
    assert (root / "etc" / "localtime").is_symlink()


# ---------------------------------------------------------------- integrity / audit


def test_integrity_reports_ownership_changes(tmp_path: Path) -> None:
    watched = tmp_path / "watched"
    watched.write_text("content\n")
    db = tmp_path / "baseline.json"
    init = run(
        [str(INTEGRITY), "init", "--db", str(db), "--path", str(watched)]
    )
    assert init.returncode == 0, init.stderr

    # Simulate a chown without requiring a privileged test runner by changing
    # the recorded baseline ownership.
    baseline = json.loads(db.read_text())
    baseline["entries"][str(watched)]["uid"] += 1
    baseline["entries"][str(watched)]["gid"] += 1
    db.write_text(json.dumps(baseline))
    check = run(
        [
            str(INTEGRITY),
            "check",
            "--db",
            str(db),
            "--path",
            str(watched),
            "--json",
        ]
    )
    assert check.returncode == 1
    report = json.loads(check.stdout)
    assert str(watched) in report["owner_changed"]


def test_vulnerability_conditions_support_ranges_and_fail_closed() -> None:
    audit = load_module("grintion_audit_fix", AUDIT)
    assert audit.is_version_vulnerable("1.2.3", ">=1.0 <2.0")
    assert not audit.is_version_vulnerable("2.0.0", ">=1.0 <2.0")
    assert audit.is_version_vulnerable("1.2.3", "!=1.2.4")
    assert audit.is_version_vulnerable("1.2.3", ">1.2.2 <=1.2.3")
    with pytest.raises(ValueError):
        audit.is_version_vulnerable("1.2.3", "~1.2")


def test_cyclonedx_sbom_uses_a_real_uuid_and_noassertion_license() -> None:
    audit = load_module("grintion_audit_sbom_fix", AUDIT)
    document = audit.generate_cyclonedx_sbom(
        {"pkg": {"version": "1.0", "release": 1, "license": ""}}
    )
    serial = document["serialNumber"].removeprefix("urn:uuid:")
    uuid.UUID(serial)
    license_entry = document["components"][0]["licenses"][0]["license"]
    assert license_entry["name"] == "NOASSERTION"


# ---------------------------------------------------------------- package manager


def test_garb_release_bump_is_an_upgrade() -> None:
    sys.path.insert(0, str(REPO_ROOT / "bin"))
    try:
        garb = load_module("grintion_garb_fix", GARB)
    finally:
        sys.path.pop(0)
    assert garb.package_version_key({"version": "1.0", "release": 2}) > \
        garb.package_version_key({"version": "1.0", "release": 1})


def test_garb_keygen_refuses_to_replace_the_trust_anchor(tmp_path: Path) -> None:
    keys = tmp_path / "keys"
    first = run([str(GARB), "keygen", str(keys)])
    assert first.returncode == 0, first.stderr
    private = keys / "private.pem"
    original = private.read_bytes()

    second = run([str(GARB), "keygen", str(keys)])
    assert second.returncode != 0
    assert "refusing to overwrite" in second.stderr
    assert private.read_bytes() == original

    forced = run([str(GARB), "keygen", str(keys), "--force"])
    assert forced.returncode == 0, forced.stderr


def test_garb_reports_the_distribution_version() -> None:
    expected = (REPO_ROOT / "VERSION").read_text().strip()
    result = run([str(GARB), "version"])
    assert result.returncode == 0
    assert expected in result.stdout


# ---------------------------------------------------------------- services / boot


def test_service_enable_writes_a_target_absolute_symlink(tmp_path: Path) -> None:
    root = tmp_path / "root"
    service = root / "etc" / "sv" / "demo"
    service.mkdir(parents=True)
    run_script = service / "run"
    run_script.write_text("#!/bin/sh\n")
    run_script.chmod(0o755)
    env = os.environ.copy()
    env["GRINTION_ROOT"] = str(root)
    result = run([str(SERVICE), "enable", "demo"], env=env)
    assert result.returncode == 0, result.stderr
    assert os.readlink(root / "var" / "service" / "demo") == "/etc/sv/demo"


def test_boot_health_selects_only_an_entry_with_the_recovery_marker(
    tmp_path: Path,
) -> None:
    state = tmp_path / "health"
    esp = tmp_path / "esp"
    (esp / "EFI" / "BOOT").mkdir(parents=True)
    conf = esp / "limine.conf"
    content = (
        "timeout: 5\n"
        "default_entry: /Grintion-OS\n"
        "\n"
        "/Grintion-OS\n"
        "    cmdline: root=UUID=1 rw\n"
        "\n"
        "/Grintion-OS (recovery)\n"
        "    cmdline: root=UUID=1 single\n"
        "\n"
        "/Grintion-OS (recovery shell)\n"
        "    cmdline: root=UUID=1 single grintion.recovery=1\n"
    )
    conf.write_text(content)
    fallback = esp / "EFI" / "BOOT" / "limine.conf"
    fallback.write_text(content)

    env = os.environ.copy()
    env["GRINTION_BOOT_HEALTH_STATE"] = str(state)
    env["GRINTION_LIMINE_CONF"] = str(conf)
    for _ in range(3):
        result = run([str(BOOT_HEALTH), "record"], env=env)
        assert result.returncode == 0, result.stderr

    updated = conf.read_text()
    assert "default_entry: /Grintion-OS (recovery shell)" in updated
    assert "default_entry: /Grintion-OS (recovery)\n" not in updated
    assert "default_entry: /Grintion-OS (recovery shell)" in fallback.read_text()


def test_firewall_fallback_uses_the_restricted_icmp_policy() -> None:
    fallback = (REPO_ROOT / "etc" / "nftables.conf").read_text()
    assert "ip protocol icmp accept" not in fallback
    assert "icmp type echo-request accept" in fallback
