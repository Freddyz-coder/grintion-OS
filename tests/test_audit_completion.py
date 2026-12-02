"""Focused regressions for the remaining repository-audit findings."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bin"))

from garblib.archive import commit_package  # noqa: E402
from garblib.common import sha256_file  # noqa: E402
from garblib.store import Paths  # noqa: E402


def test_commit_package_records_signature_provenance(tmp_path: Path) -> None:
    paths = Paths(tmp_path)
    paths.ensure_runtime()
    staging = tmp_path / "staging"
    tool = staging / "usr/bin/demo"
    tool.parent.mkdir(parents=True)
    tool.write_bytes(b"demo\n")
    metadata = {
        "schema": 1,
        "name": "demo",
        "version": "1.0",
        "release": 1,
        "arch": ["x86_64"],
        "files": [
            {
                "path": "usr/bin/demo",
                "type": "file",
                "mode": "0755",
                "sha256": sha256_file(tool),
            }
        ],
    }
    archive = tmp_path / "demo-1.0-1.garb"
    archive.write_bytes(b"archive")

    entry = commit_package(
        paths,
        staging,
        metadata,
        archive,
        provenance={"repository": "core", "signature_verified": True},
    )

    assert entry["provenance"]["repository"] == "core"
    assert entry["provenance"]["signature_verified"] is True
    assert isinstance(entry["provenance"]["verified_at"], int)


def test_installed_audit_rules_match_the_tracked_source() -> None:
    def policy_lines(path: Path) -> list[str]:
        return [
            line
            for line in path.read_text().splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]

    installed = policy_lines(ROOT / "etc/audit/audit.rules")
    source = policy_lines(ROOT / "etc/audit/rules.d/grintion.rules")
    assert installed == source
    assert "-w /etc/pam.d -p wa -k pam-config" in installed
    assert "-a always,exit -F arch=b64 -S bpf -k bpf" in installed


def test_pinned_kernel_and_pacman_database_inputs_are_checked() -> None:
    kernel = (ROOT / "build/kernel.sh").read_text()
    key = ROOT / "config/kernel-autosigner.asc"
    fingerprint = ROOT / "config/kernel-autosigner.fingerprint"
    assert key.is_file() and "BEGIN PGP PUBLIC KEY BLOCK" in key.read_text()
    assert fingerprint.read_text().strip().startswith("B8868C80")
    assert 'gpg --batch --quiet --homedir "$GNUPGHOME" --import "$AUTOSIGNER_KEY"' in kernel
    assert "VALIDSIG $fingerprint" in kernel
    assert "pinned checksum disagrees with the signed kernel.org checksum list" in kernel

    manifest = (ROOT / "config/pacman-db.sha256").read_text().splitlines()
    repos = {line.split()[1]: line.split()[0] for line in manifest if line.strip()}
    assert set(repos) == {"core.db", "extra.db", "multilib.db"}
    assert all(len(digest) == 64 for digest in repos.values())
    rootfs = (ROOT / "build/make-rootfs.sh").read_text()
    assert 'db_manifest="$CONFIG/pacman-db.sha256"' in rootfs
    assert "pacman database digest mismatch" in rootfs


def test_no_public_resolver_fallback_survives_into_installed_systems() -> None:
    head = (ROOT / "etc/resolv.conf.head").read_text()
    assert not [
        line
        for line in head.splitlines()
        if line.strip().startswith("nameserver")
    ]
    installer = (ROOT / "bin/install").read_text()
    assert "finalize_resolver_config()" in installer
    assert "No public fallback resolver is copied into an installed system" in installer
    selfheal = (ROOT / "bin/selfheal").read_text()
    assert "No public fallback resolver is hard-coded" in selfheal


def test_installed_serial_console_is_opt_in() -> None:
    installer = (ROOT / "bin/install").read_text()
    assert 'CONSOLE_ARGS="console=tty0"' in installer
    assert 'SERIAL_ARGS=""' in installer
    deploy = (ROOT / "bin/limine-deploy").read_text()
    assert 'CONSOLE_ARGS="console=tty0"' in deploy
    assert 'SERIAL_ARGS=""' in deploy
    assert "--serial" in deploy
