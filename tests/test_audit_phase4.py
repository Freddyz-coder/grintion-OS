from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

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


DESKTOP = get_bin("desktop")
WATCHDOG = get_bin("watchdog")
SELFHEAL = get_bin("selfheal")
DOCTOR = get_bin("doctor")


def test_watchdog_monitors_networkmanager_when_network_is_disabled(tmp_path: Path) -> None:
    root = tmp_path
    (root / "etc/grintion").mkdir(parents=True)
    (root / "etc/grintion/watchdog.conf").write_text(
        "SERVICES = udev, dbus, network\nMAX_RESTARTS = 3\nWINDOW_SECONDS = 60\n"
    )
    for service in ("dbus", "NetworkManager"):
        (root / "var/service" / service).mkdir(parents=True)
    env = os.environ.copy()
    env["GRINTION_ROOT"] = str(root)
    result = subprocess.run(
        [str(WATCHDOG), "status", "--json"],
        capture_output=True, text=True, check=False, env=env,
    )
    assert result.returncode == 0, result.stderr
    names = [item["service"] for item in json.loads(result.stdout)]
    assert "network" not in names
    assert "NetworkManager" in names


def _fake_pacman(proc: Path, root: Path, pid: int = 4242) -> None:
    entry = proc / str(pid)
    entry.mkdir(parents=True)
    (entry / "comm").write_text("pacman\n")
    (entry / "cmdline").write_bytes(b"pacman\0--root\0" + str(root).encode() + b"\0")


def test_selfheal_ignores_a_pacman_locking_another_root(tmp_path: Path) -> None:
    root = tmp_path / "target"
    other = tmp_path / "other"
    (root / "var/lib/pacman").mkdir(parents=True)
    (root / "var/lib/pacman/db.lck").write_text("")
    proc = tmp_path / "proc"
    _fake_pacman(proc, other)
    env = os.environ.copy()
    env["GRINTION_ROOT"] = str(root)
    env["GRINTION_PROC"] = str(proc)

    result = subprocess.run(
        [str(SELFHEAL), "plan", "--json"], capture_output=True, text=True, check=False, env=env,
    )
    assert result.returncode == 0, result.stderr
    # A pacman targeting another root does not hold this root's lock.
    assert any(item["name"] == "stale-pacman-lock" for item in json.loads(result.stdout))

    _fake_pacman(proc, root, pid=5252)
    result = subprocess.run(
        [str(SELFHEAL), "plan", "--json"], capture_output=True, text=True, check=False, env=env,
    )
    assert not any(item["name"] == "stale-pacman-lock" for item in json.loads(result.stdout))

    (proc / "5252/cmdline").unlink()
    result = subprocess.run(
        [str(SELFHEAL), "plan", "--json"], capture_output=True, text=True, check=False, env=env,
    )
    assert any(item["name"] == "stale-pacman-lock" for item in json.loads(result.stdout))


def test_doctor_ignores_a_pacman_locking_another_root(tmp_path: Path) -> None:
    root = tmp_path / "target"
    other = tmp_path / "other"
    (root / "var/lib/pacman").mkdir(parents=True)
    (root / "var/lib/pacman/db.lck").write_text("")
    proc = tmp_path / "proc"
    _fake_pacman(proc, other)
    env = os.environ.copy()
    env["GRINTION_ROOT"] = str(root)
    env["GRINTION_PROC"] = str(proc)

    result = subprocess.run(
        [str(DOCTOR), "--fix", "--dry-run"],
        capture_output=True, text=True, check=False, env=env,
    )
    assert result.returncode == 0, result.stderr
    assert "stale pacman database lock" in result.stdout

    _fake_pacman(proc, root, pid=6262)
    result = subprocess.run(
        [str(DOCTOR), "--fix", "--dry-run"],
        capture_output=True, text=True, check=False, env=env,
    )
    assert result.returncode == 0, result.stderr
    assert "stale pacman database lock" not in result.stdout


def test_run_dhcpcd_is_created_after_the_run_tmpfs_mount() -> None:
    stage1 = (REPO_ROOT / "etc/runit/1").read_text()
    assert stage1.index("mount -t tmpfs") < stage1.index("mkdir -p /run/dhcpcd")
    assert stage1.index("mount -t tmpfs") < stage1.index("chown dhcpcd:dhcpcd /run/dhcpcd")


def test_desktop_profile_is_parsed_as_data_not_executed(tmp_path: Path) -> None:
    marker = tmp_path / "executed"
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    (profiles / "evil.conf").write_text(
        f'NAME="$(touch {marker})"\n'
        'PACKAGES="bash"\n'
        'DM_BIN="/usr/bin/lightdm"\n'
    )
    env = os.environ.copy()
    env["TARGET_ROOT"] = str(tmp_path / "target")
    env["GRINTION_DESKTOP_PROFILE_DIR"] = str(profiles)
    script = (
        'GRINTION_DESKTOP_LIB_ONLY=1 source "$1"; '
        'load_profile evil "$2"; printf "%s" "$NAME"'
    )
    result = subprocess.run(
        ["bash", "-c", script, "bash", str(DESKTOP), str(profiles)],
        capture_output=True, text=True, check=False, env=env,
    )
    assert result.returncode == 0, result.stderr
    assert not marker.exists()
    assert result.stdout.startswith("$(touch ")


def test_desktop_provisions_target_accounts_without_host_nss(tmp_path: Path) -> None:
    root = tmp_path / "target"
    etc = root / "etc"
    etc.mkdir(parents=True)
    uid, gid = os.getuid(), os.getgid()
    (etc / "passwd").write_text(f"dbus:x:{uid}:{gid}:DBus:/run/dbus:/usr/bin/nologin\n")
    (etc / "group").write_text(f"dbus:x:{gid}:\n")
    (etc / "gshadow").write_text("dbus:!::\n")
    (etc / "shadow").write_text("")

    env = os.environ.copy()
    env["TARGET_ROOT"] = str(root)
    script = (
        'GRINTION_DESKTOP_LIB_ONLY=1 source "$1"; '
        'TARGET_ROOT="$2"; ensure_service_account dbus /run/dbus; '
        'ensure_service_group netdev'
    )
    result = subprocess.run(
        ["bash", "-c", script, "bash", str(DESKTOP), str(root)],
        capture_output=True, text=True, check=False, env=env,
    )
    assert result.returncode == 0, result.stderr
    shadow = (etc / "shadow").read_text()
    assert any(line.startswith("dbus:") for line in shadow.splitlines())
    assert (etc / "shadow").stat().st_mode & 0o777 == 0o600
    group = (etc / "group").read_text()
    assert any(line.startswith("netdev:") for line in group.splitlines())
    assert any(line.startswith("netdev:") for line in (etc / "gshadow").read_text().splitlines())
    home = root / "run/dbus"
    assert home.is_dir()
    assert home.stat().st_uid == uid
    assert home.stat().st_gid == gid
